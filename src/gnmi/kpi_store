from contextlib import closing
import json
import os
import socket
import sqlite3
import threading
from datetime import datetime, timezone


KPI_FIELDS = (
    "total-conferences",
    "failed-conferences",
    "failed-server-unavailable",
    "failed-network",
    "rejected-conferences",
    "active-conferences",
    "last-updated",
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class KPIStore:
    """Armazena KPIs de forma persistente e nao persistente ."""

    def __init__(self, db_path: str = "/data/kpis.db"):
        self._lock = threading.Lock()
        self._db_path = db_path
        db_dir = os.path.dirname(db_path)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)

        # Armazenamento NAO PERSISTENTE 
        self._memory = {
            "total-conferences": 0,
            "failed-conferences": 0,
            "failed-server-unavailable": 0,
            "failed-network": 0,
            "rejected-conferences": 0,
            "active-conferences": 0,
            "last-updated": _utc_now_iso(),
        }

        # Armazenamento PERSISTENTE 
        self._init_db()

    def _connect(self):
        return closing(sqlite3.connect(self._db_path))

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS kpis (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    total_conferences INTEGER NOT NULL DEFAULT 0,
                    failed_conferences INTEGER NOT NULL DEFAULT 0,
                    failed_server_unavailable INTEGER NOT NULL DEFAULT 0,
                    failed_network INTEGER NOT NULL DEFAULT 0,
                    rejected_conferences INTEGER NOT NULL DEFAULT 0,
                    active_conferences INTEGER NOT NULL DEFAULT 0,
                    last_updated TEXT NOT NULL
                )
                """
            )
            
            existing_cols = {
                row[1] for row in conn.execute("PRAGMA table_info(kpis)").fetchall()
            }
            if "failed_server_unavailable" not in existing_cols:
                conn.execute(
                    "ALTER TABLE kpis ADD COLUMN failed_server_unavailable INTEGER NOT NULL DEFAULT 0"
                )
            if "failed_network" not in existing_cols:
                conn.execute(
                    "ALTER TABLE kpis ADD COLUMN failed_network INTEGER NOT NULL DEFAULT 0"
                )

            cur = conn.execute("SELECT COUNT(*) FROM kpis WHERE id = 1")
            if cur.fetchone()[0] == 0:
                conn.execute(
                    """
                    INSERT INTO kpis (
                        id, total_conferences, failed_conferences,
                        failed_server_unavailable, failed_network,
                        rejected_conferences, active_conferences, last_updated
                    ) VALUES (1, 0, 0, 0, 0, 0, 0, ?)
                    """,
                    (_utc_now_iso(),),
                )
            conn.commit()

    def _read_persistent_locked(self) -> dict:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT total_conferences, failed_conferences,
                       failed_server_unavailable, failed_network,
                       rejected_conferences, active_conferences, last_updated
                FROM kpis WHERE id = 1
                """
            ).fetchone()
        return {
            "total-conferences": int(row[0]),
            "failed-conferences": int(row[1]),
            "failed-server-unavailable": int(row[2]),
            "failed-network": int(row[3]),
            "rejected-conferences": int(row[4]),
            "active-conferences": int(row[5]),
            "last-updated": str(row[6]),
        }

    def record_event(self, event: str, reason: str | None = None) -> dict:
        """Atualiza ambos os armazens (persistente e nao persistente) para um evento."""
        now = _utc_now_iso()
        with self._lock:
            p = self._read_persistent_locked()
            m = self._memory

            if event == "conference_started":
                p["total-conferences"] += 1
                p["active-conferences"] += 1
                m["total-conferences"] += 1
                m["active-conferences"] += 1
            elif event == "conference_ended":
                p["active-conferences"] = max(0, p["active-conferences"] - 1)
                m["active-conferences"] = max(0, m["active-conferences"] - 1)
            elif event == "conference_failed_server" or (
                event == "conference_failed" and reason != "network"
            ):
                p["failed-conferences"] += 1
                p["failed-server-unavailable"] += 1
                m["failed-conferences"] += 1
                m["failed-server-unavailable"] += 1
            elif event == "conference_failed_network" or (
                event == "conference_failed" and reason == "network"
            ):
                p["failed-conferences"] += 1
                p["failed-network"] += 1
                m["failed-conferences"] += 1
                m["failed-network"] += 1
            elif event == "conference_rejected":
                p["rejected-conferences"] += 1
                m["rejected-conferences"] += 1
            else:
                raise ValueError(f"Evento KPI desconhecido: {event}")

            p["last-updated"] = now
            m["last-updated"] = now

            with self._connect() as conn:
                conn.execute(
                    """
                    UPDATE kpis
                    SET total_conferences = ?,
                        failed_conferences = ?,
                        failed_server_unavailable = ?,
                        failed_network = ?,
                        rejected_conferences = ?,
                        active_conferences = ?,
                        last_updated = ?
                    WHERE id = 1
                    """,
                    (
                        p["total-conferences"],
                        p["failed-conferences"],
                        p["failed-server-unavailable"],
                        p["failed-network"],
                        p["rejected-conferences"],
                        p["active-conferences"],
                        p["last-updated"],
                    ),
                )
                conn.commit()

            return {"persistent": p, "non-persistent": dict(m)}

    def snapshot(self) -> dict:
        """Devolve a arvore completa em conformidade com conference-control.yang."""
        with self._lock:
            return {
                "conference-control": {
                    "kpis": {
                        "persistent": self._read_persistent_locked(),
                        "non-persistent": dict(self._memory),
                    }
                }
            }

    def get_by_path(self, path_elems: list[str]):
        """Resolve um caminho YANG (lista de elementos) para o valor correspondente."""
        node = self.snapshot()
        for elem in path_elems:
            if not elem:
                continue
            if isinstance(node, dict) and elem in node:
                node = node[elem]
            else:
                raise KeyError("/" + "/".join(path_elems))
        return node


def start_udp_listener(store: KPIStore, host: str = "0.0.0.0", port: int = 9999) -> threading.Thread:
    """Inicia listener UDP em background para receber eventos do Kamailio."""

    def _serve():
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.bind((host, port))
        print(f"[KPI-UDP] A escutar eventos em {host}:{port}", flush=True)
        while True:
            try:
                data, addr = sock.recvfrom(4096)
                payload = json.loads(data.decode("utf-8"))
                event = payload.get("event")
                reason = payload.get("reason")
                if event:
                    state = store.record_event(event, reason=reason)
                    print(
                        f"[KPI-UDP] Evento '{event}' de {addr[0]} -> "
                        f"persist={state['persistent']} | mem={state['non-persistent']}",
                        flush=True,
                    )
            except Exception as exc:
                print(f"[KPI-UDP] Erro ao processar pacote: {exc}", flush=True)

    t = threading.Thread(target=_serve, daemon=True)
    t.start()
    return t
