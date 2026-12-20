from concurrent import futures
import json
import os
import threading
import time

import grpc

import gnmi_pb2
import gnmi_pb2_grpc
from kpi_store import KPIStore, start_udp_listener


def _path_to_elems(prefix: gnmi_pb2.Path, path: gnmi_pb2.Path) -> list[str]:
    elems = []
    if prefix:
        elems.extend(e.name for e in prefix.elem if e.name)
    if path:
        elems.extend(e.name for e in path.elem if e.name)
    return elems


def _to_typed_value(value, encoding: int) -> gnmi_pb2.TypedValue:
    if isinstance(value, dict):
        raw = json.dumps(value).encode("utf-8")
        if encoding == gnmi_pb2.JSON_IETF:
            return gnmi_pb2.TypedValue(json_ietf_val=raw)
        return gnmi_pb2.TypedValue(json_val=raw)
    if isinstance(value, bool):
        return gnmi_pb2.TypedValue(bool_val=value)
    if isinstance(value, int):
        if value < 0:
            return gnmi_pb2.TypedValue(int_val=value)
        return gnmi_pb2.TypedValue(uint_val=value)
    if isinstance(value, float):
        return gnmi_pb2.TypedValue(float_val=value)
    return gnmi_pb2.TypedValue(string_val=str(value))


class ConferenceGNMIServicer(gnmi_pb2_grpc.gNMIServicer):
    """Implementacao do servidor gNMI para KPIs do ConferenceControl 2.0."""

    def __init__(self, store: KPIStore):
        self.store = store

    def Capabilities(self, request, context):
        return gnmi_pb2.CapabilityResponse(
            supported_models=[
                gnmi_pb2.ModelData(
                    name="conference-control",
                    organization="ACME Operador - IGRS 2026/27",
                    version="2026-12-20",
                )
            ],
            supported_encodings=[gnmi_pb2.JSON, gnmi_pb2.JSON_IETF],
            gNMI_version="0.8.0",
        )

    def Get(self, request, context):
        now_ns = time.time_ns()
        paths = list(request.path) if request.path else [gnmi_pb2.Path()]
        updates = []

        for p in paths:
            elems = _path_to_elems(request.prefix, p)
            try:
                value = self.store.get_by_path(elems)
            except KeyError as missing:
                context.abort(grpc.StatusCode.NOT_FOUND, f"Caminho YANG inexistente: {missing}")

            updates.append(
                gnmi_pb2.Update(
                    path=gnmi_pb2.Path(elem=[gnmi_pb2.PathElem(name=e) for e in elems]),
                    val=_to_typed_value(value, request.encoding),
                )
            )

        return gnmi_pb2.GetResponse(
            notification=[gnmi_pb2.Notification(timestamp=now_ns, update=updates)]
        )

    def Set(self, request, context):
        context.abort(
            grpc.StatusCode.UNIMPLEMENTED,
            "Os KPIs sao de leitura apenas (config false no modelo YANG).",
        )

    def Subscribe(self, request_iterator, context):
        stop_event = threading.Event()
        context.add_callback(stop_event.set)

        for req in request_iterator:
            if not req.HasField("subscribe"):
                continue
            sub_list = req.subscribe
            subs = list(sub_list.subscription) if sub_list.subscription else [gnmi_pb2.Subscription()]
            encoding = sub_list.encoding

            def _build_notification():
                updates = []
                snapshot = []
                for s in subs:
                    elems = _path_to_elems(sub_list.prefix, s.path)
                    try:
                        value = self.store.get_by_path(elems)
                    except KeyError as missing:
                        context.abort(grpc.StatusCode.NOT_FOUND, f"Caminho YANG inexistente: {missing}")
                    snapshot.append(value)
                    updates.append(
                        gnmi_pb2.Update(
                            path=gnmi_pb2.Path(elem=[gnmi_pb2.PathElem(name=e) for e in elems]),
                            val=_to_typed_value(value, encoding),
                        )
                    )
                notif = gnmi_pb2.SubscribeResponse(
                    update=gnmi_pb2.Notification(timestamp=time.time_ns(), update=updates)
                )
                return notif, snapshot

            # Envia estado inicial + sync_response
            notif, last_snapshot = _build_notification()
            yield notif
            yield gnmi_pb2.SubscribeResponse(sync_response=True)

            if sub_list.mode == gnmi_pb2.SubscriptionList.ONCE:
                return

            if sub_list.mode == gnmi_pb2.SubscriptionList.POLL:
                for poll_req in request_iterator:
                    if poll_req.HasField("poll"):
                        notif, _ = _build_notification()
                        yield notif
                        yield gnmi_pb2.SubscribeResponse(sync_response=True)
                return

            # Modo STREAM
            on_change_only = all(s.mode == gnmi_pb2.SubscriptionMode.ON_CHANGE for s in subs)
            interval_s = 0.5 if on_change_only else 2.0
            if subs and subs[0].sample_interval > 0:
                interval_s = max(0.5, subs[0].sample_interval / 1e9)

            while not stop_event.wait(interval_s) and context.is_active():
                notif, snapshot = _build_notification()
                if on_change_only and snapshot == last_snapshot:
                    continue
                last_snapshot = snapshot
                yield notif
            return


def serve():
    db_path = os.getenv("KPI_DB_PATH", "/data/kpis.db")
    udp_port = int(os.getenv("KPI_UDP_PORT", "9999"))
    gnmi_port = int(os.getenv("GNMI_PORT", "50051"))

    store = KPIStore(db_path=db_path)
    start_udp_listener(store, host="0.0.0.0", port=udp_port)

    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    gnmi_pb2_grpc.add_gNMIServicer_to_server(ConferenceGNMIServicer(store), server)
    server.add_insecure_port(f"[::]:{gnmi_port}")
    server.start()
    print(f"[gNMI] Servidor gNMI ativo na porta {gnmi_port} (SQLite: {db_path})", flush=True)
    server.wait_for_termination()


if __name__ == "__main__":
    serve()
