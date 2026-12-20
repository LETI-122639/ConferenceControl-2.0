import argparse
import json
import socket
import sys

import grpc

import gnmi_pb2
import gnmi_pb2_grpc


def _parse_path(path_str: str) -> gnmi_pb2.Path:
    elems = [e for e in path_str.strip("/").split("/") if e]
    return gnmi_pb2.Path(elem=[gnmi_pb2.PathElem(name=e) for e in elems])


def _format_val(val: gnmi_pb2.TypedValue):
    kind = val.WhichOneof("value")
    if kind in ("json_val", "json_ietf_val"):
        raw = getattr(val, kind).decode("utf-8")
        return json.loads(raw)
    if kind is None:
        return None
    return getattr(val, kind)


def cmd_capabilities(stub):
    resp = stub.Capabilities(gnmi_pb2.CapabilityRequest())
    print(f"gNMI Version: {resp.gNMI_version}")
    print("Supported Models:")
    for m in resp.supported_models:
        print(f"  - {m.name} (org={m.organization}, version={m.version})")
    print("Supported Encodings:", [gnmi_pb2.Encoding.Name(e) for e in resp.supported_encodings])


def cmd_get(stub, path_str: str):
    req = gnmi_pb2.GetRequest(
        path=[_parse_path(path_str)],
        type=gnmi_pb2.GetRequest.STATE,
        encoding=gnmi_pb2.JSON_IETF,
    )
    resp = stub.Get(req)
    for notif in resp.notification:
        for upd in notif.update:
            path = "/" + "/".join(e.name for e in upd.path.elem)
            print(f"Path: {path}")
            print(json.dumps(_format_val(upd.val), indent=2, ensure_ascii=False))


def cmd_subscribe(stub, path_str: str, mode: str, count: int):
    sub_mode = (
        gnmi_pb2.SubscriptionList.ONCE
        if mode == "once"
        else gnmi_pb2.SubscriptionList.STREAM
    )
    req = gnmi_pb2.SubscribeRequest(
        subscribe=gnmi_pb2.SubscriptionList(
            subscription=[
                gnmi_pb2.Subscription(
                    path=_parse_path(path_str),
                    mode=gnmi_pb2.SAMPLE,
                    sample_interval=2_000_000_000,
                )
            ],
            mode=sub_mode,
            encoding=gnmi_pb2.JSON_IETF,
        )
    )
    received = 0
    for resp in stub.Subscribe(iter([req])):
        if resp.HasField("sync_response"):
            print("[sync_response=true]")
            if mode == "once":
                break
        elif resp.HasField("update"):
            received += 1
            for upd in resp.update.update:
                path = "/" + "/".join(e.name for e in upd.path.elem)
                print(f"[{received}] {path}: {json.dumps(_format_val(upd.val), ensure_ascii=False)}")
            if count > 0 and received >= count:
                break


def cmd_emit(host: str, udp_port: int, event: str):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.sendto(json.dumps({"event": event}).encode("utf-8"), (host, udp_port))
    print(f"Evento '{event}' enviado para {host}:{udp_port}")


def main():
    parser = argparse.ArgumentParser(description="Cliente gNMI - ConferenceControl 2.0")
    parser.add_argument("--target", default="localhost:50051", help="Endereco host:porta do servidor gNMI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("capabilities", help="Consultar Capabilities gNMI")

    p_get = sub.add_parser("get", help="Consultar KPIs via gNMI Get")
    p_get.add_argument("path", nargs="?", default="/conference-control/kpis")

    p_sub = sub.add_parser("subscribe", help="Subscrever KPIs via gNMI Subscribe")
    p_sub.add_argument("path", nargs="?", default="/conference-control/kpis")
    p_sub.add_argument("--mode", choices=["once", "stream"], default="once")
    p_sub.add_argument("--count", type=int, default=3)

    p_emit = sub.add_parser("emit", help="Simular envio de evento KPI (UDP) como o Kamailio")
    p_emit.add_argument(
        "event",
        choices=[
            "conference_started",
            "conference_ended",
            "conference_failed_server",
            "conference_failed_network",
            "conference_failed",
            "conference_rejected",
        ],
    )
    p_emit.add_argument("--udp-host", default="localhost")
    p_emit.add_argument("--udp-port", type=int, default=9999)

    args = parser.parse_args()
    if args.cmd == "emit":
        cmd_emit(args.udp_host, args.udp_port, args.event)
        return

    with grpc.insecure_channel(args.target) as channel:
        stub = gnmi_pb2_grpc.gNMIStub(channel)
        if args.cmd == "capabilities":
            cmd_capabilities(stub)
        elif args.cmd == "get":
            cmd_get(stub, args.path)
        elif args.cmd == "subscribe":
            cmd_subscribe(stub, args.path, args.mode, args.count)


if __name__ == "__main__":
    main()
