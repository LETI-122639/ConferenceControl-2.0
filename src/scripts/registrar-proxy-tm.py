import os
import json
import socket
import sqlite3
from contextlib import contextmanager
import KSR as KSR

CONF_ROOMS = ("common", "team")
TEAM_LEADERS = ("leadear", "leader")
CONF_HOST, CONF_PORT = "conferencia", 5070
STATE_DB = "/tmp/kamailio_conf_state.db"


def emit_kpi(event):
    host = os.getenv("KPI_HOST")
    if not host:
        return
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.sendto(json.dumps({"event": event}).encode(), (host, int(os.getenv("KPI_UDP_PORT", "9999"))))
    except Exception as exc:
        KSR.err("Erro ao enviar KPI '%s': %s\n" % (event, exc))


def _host_ok(host):
    try:
        socket.gethostbyname(host)
        return True
    except Exception:
        return False


def _is_leader(user):
    return (user or "").strip().lower() in TEAM_LEADERS


def _is_deregister(contact):
    return (KSR.hdr.get("Expires") or "").strip() == "0" or "expires=0" in (contact or "").lower().replace(" ", "")


def _dtmf_decision(body):
    text = (body or "").strip()
    if text in ("#", "*"):
        return text
    for line in text.splitlines():
        if line.strip().lower().startswith("signal="):
            sig = line.split("=", 1)[1].strip()
            if sig in ("#", "*"):
                return sig
    return None


@contextmanager
def _db():
    """Transacao atomica em SQLite para partilhar estado entre os processos (children=4) do Kamailio."""
    conn = sqlite3.connect(STATE_DB, timeout=5.0, isolation_level=None)
    try:
        conn.execute("BEGIN IMMEDIATE")
        yield conn
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def _init_db():
    with _db() as c:
        c.execute("CREATE TABLE IF NOT EXISTS conf_legs (call_id TEXT PRIMARY KEY, room TEXT, state TEXT, reply_code INT DEFAULT 0, is_leader INT DEFAULT 0)")
        c.execute("CREATE TABLE IF NOT EXISTS team_state (key TEXT PRIMARY KEY, value TEXT)")
        c.execute("CREATE TABLE IF NOT EXISTS team_queue (id INTEGER PRIMARY KEY AUTOINCREMENT, call_id TEXT UNIQUE, caller_aor TEXT, tindex INT, tlabel INT)")
        for tbl in ("conf_legs", "team_state", "team_queue"):
            c.execute("DELETE FROM " + tbl)


def _save_leader(user, ip, port):
    if user and ip and port:
        with _db() as c:
            c.execute("INSERT OR REPLACE INTO team_state VALUES ('leader_user', ?)", (user,))
            c.execute("INSERT OR REPLACE INTO team_state VALUES ('leader_contact', ?)", ("sip:%s@%s:%s" % (user, ip, port),))


def _get_leader_target(domain):
    with _db() as c:
        rows = dict(c.execute("SELECT key, value FROM team_state").fetchall())
    turi = "sip:%s@%s" % (rows.get("leader_user", TEAM_LEADERS[0]), domain)
    return rows.get("leader_contact") or turi, turi


def _target_room():
    u = (KSR.pv.get("$rU") or KSR.pv.get("$tU") or "").lower()
    return u if u in CONF_ROOMS else None


def mod_init():
    KSR.info("===== Python KEMI mod_init\n")
    _init_db()
    return kamailio()


class kamailio:
    def __init__(self):
        KSR.info("===== kamailio.__init__\n")

    def child_init(self, rank):
        return 0

    def _relay_to_conf(self, room, is_leader=False, in_tm=False):
        call_id = KSR.pv.get("$ci") or ""
        reply = KSR.tm.t_reply if in_tm else KSR.sl.send_reply
        if not _host_ok(CONF_HOST):
            emit_kpi("conference_failed_server")
            reply(503, "Service Unavailable")
            return 1
        with _db() as c:
            c.execute("INSERT OR REPLACE INTO conf_legs VALUES (?, ?, 'pending', 0, ?)", (call_id, room, int(is_leader)))
        KSR.pv.sets("$ru", "sip:%s@%s:%d" % (room, CONF_HOST, CONF_PORT))
        if not in_tm:
            KSR.rr.record_route()
        KSR.tm.t_set_fr(15000, 5000)
        KSR.tm.t_on_reply("ksr_onreply_conference")
        KSR.tm.t_on_failure("ksr_failure_route_INVITE")
        if KSR.tm.t_relay() < 0:
            with _db() as c:
                deleted = c.execute("DELETE FROM conf_legs WHERE call_id=? AND state='pending'", (call_id,)).rowcount
            if deleted:
                emit_kpi("conference_failed_network")
            reply(503, "Service Unavailable")
        return 1

    def _notify_leader(self, caller_aor, domain):
        ruri, turi = _get_leader_target(domain)
        KSR.pv.sets("$uac_req(method)", "MESSAGE")
        KSR.pv.sets("$uac_req(ruri)", ruri)
        KSR.pv.sets("$uac_req(furi)", "sip:team@" + domain)
        KSR.pv.sets("$uac_req(turi)", turi)
        KSR.pv.sets("$uac_req(hdrs)", "Content-Type: text/plain\r\n")
        KSR.pv.sets("$uac_req(body)", "%s pretende aceder a sala da equipa" % caller_aor)
        KSR.uac.uac_req_send()

    def _handle_team_invite(self, domain):
        from_user = (KSR.pv.get("$fU") or "").strip().lower()
        if _is_leader(from_user):
            _save_leader(from_user, KSR.pv.get("$si"), KSR.pv.get("$sp"))
            return self._relay_to_conf("team", is_leader=True)

        with _db() as c:
            room_open = c.execute("SELECT COUNT(*) FROM conf_legs WHERE room='team' AND state='active' AND is_leader=1").fetchone()[0] > 0
        if not room_open:
            emit_kpi("conference_rejected")
            KSR.sl.send_reply(480, "Temporarily Unavailable")
            return 1

        if not _host_ok(CONF_HOST):
            emit_kpi("conference_failed_server")
            KSR.sl.send_reply(503, "Service Unavailable")
            return 1

        call_id = KSR.pv.get("$ci") or ""
        caller_aor = KSR.pv.get("$fu") or ("sip:%s@%s" % (from_user, domain))
        with _db() as c:
            already_queued = c.execute("SELECT 1 FROM team_queue WHERE call_id=?", (call_id,)).fetchone() is not None
        if already_queued:
            KSR.sl.send_reply(100, "Trying")
            return 1

        KSR.rr.record_route()
        KSR.pv.sets("$ru", "sip:team@%s:%d" % (CONF_HOST, CONF_PORT))
        KSR.tm.t_set_fr(60000, 60000)
        KSR.sl.send_reply(100, "Trying")
        if KSR.tmx.t_suspend() <= 0:
            KSR.sl.send_reply(500, "Server Internal Error")
            return 1

        tindex, tlabel = int(KSR.pv.get("$T(id_index)")), int(KSR.pv.get("$T(id_label)"))
        with _db() as c:
            inserted = c.execute("INSERT OR IGNORE INTO team_queue (call_id, caller_aor, tindex, tlabel) VALUES (?, ?, ?, ?)", (call_id, caller_aor, tindex, tlabel)).rowcount
        if inserted:
            self._notify_leader(caller_aor, domain)
        return 1

    def _handle_leader_decision(self, decision):
        with _db() as c:
            row = c.execute("SELECT id, tindex, tlabel FROM team_queue ORDER BY id ASC LIMIT 1").fetchone()
            if row:
                c.execute("DELETE FROM team_queue WHERE id=?", (row[0],))
        if not row:
            return 1
        if decision == "#":
            KSR.tmx.t_continue(row[1], row[2], "ksr_team_approve")
        elif decision == "*":
            emit_kpi("conference_rejected")
            KSR.tmx.t_continue(row[1], row[2], "ksr_team_reject")
        return 1

    def ksr_team_approve(self, msg):
        return self._relay_to_conf("team", is_leader=False, in_tm=True)

    def ksr_team_reject(self, msg):
        KSR.tm.t_reply(603, "Decline")
        return 1

    def ksr_team_closed_abort(self, msg):
        KSR.tm.t_reply(480, "Temporarily Unavailable")
        return 1

    def ksr_request_route(self, msg):
        domain = os.getenv("SIP_DOMAIN") or ""
        method = msg.Method

        if method == "REGISTER":
            if KSR.pv.get("$td") != domain:
                KSR.sl.send_reply(403, "Forbidden")
                return 1
            to_user = (KSR.pv.get("$tU") or "").strip().lower()
            if _is_leader(to_user):
                if _is_deregister(KSR.hdr.get("Contact")):
                    with _db() as c:
                        c.execute("DELETE FROM team_state WHERE key='leader_contact'")
                else:
                    _save_leader(to_user, KSR.pv.get("$si"), KSR.pv.get("$sp"))
            KSR.registrar.save("location", 0)
            return 1

        if method == "INVITE":
            room = _target_room()
            if KSR.pv.get("$fd") != domain:
                if room:
                    emit_kpi("conference_rejected")
                KSR.sl.send_reply(403, "Forbidden")
                return 1

            # Destino de teste para simular falha de rede (timeout)
            if KSR.pv.get("$tu") == "sip:nobody@sipnet.a":
                call_id = KSR.pv.get("$ci") or ""
                with _db() as c:
                    c.execute("INSERT OR REPLACE INTO conf_legs VALUES (?, 'test_fail', 'pending', 0, 0)", (call_id,))
                KSR.pv.sets("$ru", "sip:nobody@sipnet.alice:9999")
                KSR.tm.t_on_reply("ksr_onreply_conference")
                KSR.tm.t_on_failure("ksr_failure_route_INVITE")
                if KSR.tm.t_relay() < 0:
                    emit_kpi("conference_failed_network")
                    KSR.sl.send_reply(503, "Service Unavailable")
                return 1

            if KSR.pv.get("$td") == domain and room == "common":
                return self._relay_to_conf("common")
            if KSR.pv.get("$td") == domain and room == "team":
                return self._handle_team_invite(domain)

            if KSR.pv.get("$td") != domain:
                KSR.rr.record_route()
                KSR.tm.t_relay()
                return 1

            if KSR.registrar.lookup("location") == 1:
                KSR.rr.record_route()
                KSR.tm.t_relay()
            else:
                KSR.sl.send_reply(404, "Not found")
            return 1

        if method == "INFO":
            if KSR.pv.get("$fd") == domain and _is_leader(KSR.pv.get("$fU")):
                dec = _dtmf_decision(KSR.pv.get("$rb"))
                if dec:
                    KSR.sl.send_reply(200, "OK")
                    return self._handle_leader_decision(dec)
            if KSR.rr.loose_route() > 0:
                KSR.tm.t_relay()
                return 1
            KSR.sl.send_reply(403, "Forbidden")
            return 1

        if method == "MESSAGE":
            if KSR.pv.get("$fd") != domain:
                KSR.sl.send_reply(403, "Forbidden")
                return 1
            if _is_leader(KSR.pv.get("$fU")):
                dec = _dtmf_decision(KSR.pv.get("$rb"))
                if dec:
                    KSR.sl.send_reply(200, "OK")
                    return self._handle_leader_decision(dec)
            if KSR.pv.get("$td") == domain and KSR.registrar.lookup("location") != 1:
                KSR.sl.send_reply(404, "Not found")
                return 1
            KSR.tm.t_relay()
            return 1

        if method == "ACK":
            if KSR.rr.loose_route() > 0:
                KSR.tm.t_relay()
            else:
                KSR.tm.t_check_trans()
            return 1

        if method == "BYE":
            call_id = KSR.pv.get("$ci") or ""
            ended_room, pending_to_abort = False, []
            with _db() as c:
                row = c.execute("SELECT room, is_leader FROM conf_legs WHERE call_id=? AND state='active'", (call_id,)).fetchone()
                if row:
                    c.execute("DELETE FROM conf_legs WHERE call_id=?", (call_id,))
                    ended_room = c.execute("SELECT COUNT(*) FROM conf_legs WHERE room=? AND state='active'", (row[0],)).fetchone()[0] == 0
                    if row[0] == "team" and row[1] == 1:
                        leaders_left = c.execute("SELECT COUNT(*) FROM conf_legs WHERE room='team' AND state='active' AND is_leader=1").fetchone()[0]
                        if leaders_left == 0:
                            pending_to_abort = c.execute("SELECT tindex, tlabel FROM team_queue ORDER BY id ASC").fetchall()
                            c.execute("DELETE FROM team_queue")
            if ended_room:
                emit_kpi("conference_ended")
            for tindex, tlabel in pending_to_abort:
                emit_kpi("conference_rejected")
                KSR.tmx.t_continue(tindex, tlabel, "ksr_team_closed_abort")
            if KSR.rr.loose_route() <= 0:
                KSR.registrar.lookup("location")
            KSR.tm.t_relay()
            return 1

        if method == "CANCEL":
            call_id = KSR.pv.get("$ci") or ""
            with _db() as c:
                c.execute("DELETE FROM conf_legs WHERE call_id=? AND state='pending'", (call_id,))
                c.execute("DELETE FROM team_queue WHERE call_id=?", (call_id,))
            if KSR.tm.t_check_trans() > 0:
                KSR.tm.t_relay()
            return 1

        KSR.sl.send_reply(403, "Forbiden method")
        return 1

    def ksr_reply_route(self, msg):
        return 1

    def ksr_onreply_conference(self, msg):
        status = int(KSR.pv.get("$rs") or 0)
        call_id = KSR.pv.get("$ci") or ""
        if (KSR.pv.get("$rm") or "") == "INVITE" and call_id:
            if 200 <= status < 300:
                with _db() as c:
                    row = c.execute("SELECT room, state FROM conf_legs WHERE call_id=?", (call_id,)).fetchone()
                    if row and row[1] != "active":
                        was_empty = c.execute("SELECT COUNT(*) FROM conf_legs WHERE room=? AND state='active'", (row[0],)).fetchone()[0] == 0
                        c.execute("UPDATE conf_legs SET state='active', reply_code=200 WHERE call_id=?", (call_id,))
                        if was_empty:
                            emit_kpi("conference_started")
            elif status >= 400:
                with _db() as c:
                    c.execute("UPDATE conf_legs SET reply_code=? WHERE call_id=? AND state='pending'", (status, call_id))
        return 1

    def ksr_onsend_route(self, msg):
        return 1

    def ksr_failure_route_INVITE(self, msg):
        call_id = KSR.pv.get("$ci") or ""
        with _db() as c:
            row = c.execute("SELECT reply_code FROM conf_legs WHERE call_id=? AND state='pending'", (call_id,)).fetchone()
            if row is not None:
                c.execute("DELETE FROM conf_legs WHERE call_id=? AND state='pending'", (call_id,))
        if KSR.tm.t_is_canceled() == 1 or row is None:
            return 1
        emit_kpi("conference_failed_server" if row[0] >= 400 else "conference_failed_network")
        return 1
