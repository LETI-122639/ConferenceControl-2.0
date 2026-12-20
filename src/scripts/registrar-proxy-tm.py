import sys
import os
import KSR as KSR

# Mandatory function - module initiation
def mod_init():
    KSR.info("===== from Python mod init\n")
    return kamailio()

class kamailio:
    # Mandatory function - Kamailio class initiation
    def __init__(self):
        KSR.info('===== kamailio.__init__\n')

    # Mandatory function - Kamailio subprocesses
    def child_init(self, rank):
        KSR.info('===== kamailio.child_init(%d)\n' % rank)
        return 0

    # Function called for REQUEST messages received
    def ksr_request_route(self, msg):
        # Get the local domain value
        local_domain = os.getenv("SIP_DOMAIN") or ""

        # Working as a Registrar server
        if (msg.Method == "REGISTER"):
            KSR.info("REGISTER R-URI: " + KSR.pv.get("$ru") + "\n")
            KSR.info("            To: " + KSR.pv.get("$tu") +
                     " Contact: " + KSR.hdr.get("Contact") + "\n")

            # Rejeitar registos de dominios que nao sejam acme.operador
            if (KSR.pv.get("$td") != local_domain):
                KSR.sl.send_reply(403, "Forbidden")
                return 1

            # Registo / deregisto (expires=0 remove o contacto); o save() envia o 200 OK
            KSR.registrar.save('location', 0)
            return 1

        # Working as a Redirect server
        if (msg.Method == "INVITE"):
            KSR.info("INVITE R-URI: " + KSR.pv.get("$ru") + "\n")
            KSR.info("        From: " + KSR.pv.get("$fu") +
                     " To: " + KSR.pv.get("$tu") + "\n")

            if (KSR.pv.get("$fd") != local_domain):
                KSR.sl.send_reply(403, "Forbidden")
                return 1

            # A special destination with the objective of failing...
            if (KSR.pv.get("$tu") == "sip:nobody@sipnet.a"):
                KSR.pv.sets("$ru", "sip:nobody@sipnet.alice:9999")
                KSR.tm.t_on_failure("ksr_failure_route_INVITE")
                KSR.tm.t_relay()
                return 1

            # Sala comum: utilizadores de acme.operador vao para o servidor de conferencias
            if (KSR.pv.get("$td") == local_domain and KSR.pv.get("$rU").lower() == "common"):
                KSR.pv.sets("$ru", "sip:common@conferencia:5070")
                KSR.rr.record_route()  # BYE/ACK passam pelo proxy
                KSR.tm.t_relay()
                return 1

            if (KSR.pv.get("$td") != local_domain):
                KSR.rr.record_route()  # BYE/ACK passam pelo proxy
                KSR.tm.t_relay()
                return 1

            if (KSR.pv.get("$td") == local_domain):
                if (KSR.registrar.lookup("location") == 1):
                    KSR.info("  lookup changed R-URI to : " + KSR.pv.get("$ru") + "\n")
                    KSR.rr.record_route()  # BYE/ACK passam pelo proxy
                    KSR.tm.t_relay()
                    return 1
                else:
                    KSR.sl.send_reply(404, "Not found")
                    return 1

        if (msg.Method == "ACK"):
            KSR.info("ACK R-URI: " + KSR.pv.get("$ru") + "\n")
            KSR.rr.loose_route()
            KSR.registrar.lookup("location")
            KSR.tm.t_relay()
            return 1

        if (msg.Method == "BYE"):
            KSR.info("BYE R-URI: " + KSR.pv.get("$ru") + "\n")
            KSR.rr.loose_route()
            KSR.registrar.lookup("location")
            KSR.tm.t_relay()
            return 1

        if (msg.Method == "CANCEL"):
            KSR.info("CANCEL R-URI: " + KSR.pv.get("$ru") + "\n")
            KSR.rr.loose_route()
            KSR.registrar.lookup("location")
            KSR.tm.t_relay()
            return 1

        # If this part is reached then Method is not allowed
        KSR.sl.send_reply(403, "Forbiden method")
        return 1

    # Function called for REPLY messages received
    def ksr_reply_route(self, msg):
        KSR.info("===== response - from kamailio python script\n")
        KSR.info("      Status is:" + str(KSR.pv.get("$rs")) + "\n")
        return 1

    # Function called for messages sent/transit
    def ksr_onsend_route(self, msg):
        KSR.info("===== onsend route - from kamailio python script\n")
        KSR.info("      %s\n" % (msg.Type))
        return 1

    # Special function for INVITE methods (on failure)
    def ksr_failure_route_INVITE(self, msg):
        KSR.info("===== INVITE failure route - from kamailio python script\n")
        return 1
