#!/usr/bin/env python3
"""Offline protobuf oracle for Version/Verack/Ready, using original Kaspa .proto files."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
SCHEMA = HERE.parents[1] / "protocol" / "p2p" / "proto"
ID = b"abcdefghijklmnop"
TN10 = b"kaspa-testnet-10"
IP4 = bytes([192, 0, 2, 7])
IP6 = bytes.fromhex("20010db8000000000000000000000001")
MASK64 = 2**64 - 1


def quote(raw):
    return '"' + "".join(f"\\{b:03o}" for b in raw) + '"'


def baseline(**changes):
    v = dict(version=11, services=0, timestamp=0, ip=None, address_timestamp=0, port=0,
             peer_id=ID, agent=b"/lab:0.9/", relay=False, subnet=None, network=TN10)
    v.update(changes)
    return v


def text_version(v):
    fields = [f"protocolVersion: {v['version']}", f"services: {v['services']}",
              f"timestamp: {v['timestamp']}", f"id: {quote(v['peer_id'])}",
              f"userAgent: {quote(v['agent'])}", f"disableRelayTx: {str(v['relay']).lower()}",
              f"network: {quote(v['network'])}"]
    if v["ip"] is not None:
        fields.append("address { timestamp: %d ip: %s port: %d }" %
                      (v["address_timestamp"], quote(v["ip"]), v["port"]))
    if v["subnet"] is not None:
        fields.append("subnetworkId { bytes: %s }" % quote(v["subnet"]))
    return "version { " + " ".join(fields) + " }"


def blood_value(v):
    address = ".None"
    if v["ip"] is not None:
        address = ".Some(WireAddress { timestamp_bits: %d, ip: %s, port: %d })" % (
            v["address_timestamp"] & MASK64, list(v["ip"]), v["port"])
    subnet = ".None" if v["subnet"] is None else f".Some({list(v['subnet'])})"
    return ("VersionInfo { protocol_version: %d, services: %d, timestamp_bits: %d, "
            "address: %s, peer_id: %s, user_agent: %s, disable_relay_tx: %s, "
            "subnetwork_id: %s, network: %s }" % (
                v["version"], v["services"], v["timestamp"] & MASK64, address,
                list(v["peer_id"]), list(v["agent"]), str(v["relay"]).lower(),
                subnet, list(v["network"])))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blood", required=True, type=Path)
    parser.add_argument("--protoc", default=shutil.which("protoc") or shutil.which("vtkprotoc-pv5.13"))
    parser.add_argument("--native", action="store_true")
    args = parser.parse_args()
    if not args.protoc:
        parser.error("supply --protoc PATH")
    blood = str(args.blood.resolve(strict=True))
    protoc = str(Path(args.protoc).resolve(strict=True))
    enc = [protoc, f"-I{SCHEMA}", "--encode=protowire.KaspadMessage", "messages.proto"]

    def record(text):
        return list(subprocess.check_output(enc, input=text.encode("ascii")))

    valid = [
        baseline(version=n) for n in (0, 1, 9, 10, 11, 12, 127, 128, 2**32 - 1)
    ]
    valid += [
        baseline(services=2**64 - 1, timestamp=-1, ip=IP4, address_timestamp=-2,
                 port=65535, agent="é".encode(), relay=True),
        baseline(timestamp=-(2**63), ip=IP6, address_timestamp=-(2**63), port=0),
        baseline(timestamp=2**63 - 1, ip=IP4, address_timestamp=2**63 - 1, port=1234),
        baseline(services=2**63, timestamp=128, agent=b"a" * 128),
        baseline(services=127, timestamp=127, agent=b"a" * 127),
        baseline(ip=IP6, port=1, agent="龍".encode() * 85),
        baseline(agent=b"a" * 256),
        baseline(agent=b""),
        baseline(network=b""),
        baseline(network=b"kaspa-testnet-12"),
        baseline(network=b"n" * 64),
        baseline(peer_id=bytes(16)),
        baseline(subnet=bytes(20)),
        baseline(subnet=bytes(range(20)), ip=IP6, port=3210, relay=True),
    ]
    negatives = [
        baseline(peer_id=b"a" * 15),
        baseline(peer_id=b"a" * 17),
        baseline(ip=bytes(5), port=0),
        baseline(ip=IP4, port=65536),
        baseline(subnet=bytes(19)),
        baseline(subnet=bytes(21)),
        baseline(agent=b"a" * 257),
        baseline(network=b"n" * 65),
    ]
    lines = ["namespace kaspa.peerhandshake", ""]
    for i, v in enumerate(valid):
        wire = record(text_version(v))
        lines.extend((f'test "protoc version case {i}" {{',
                      f"    assert fixture({blood_value(v)}, {wire})", "}", ""))
    for i, v in enumerate(negatives):
        wire = record(text_version(v))
        lines.extend((f'test "protoc strict policy malformed case {i}" {{',
                      f"    assert decode_message({wire}).is_none()", "}", ""))
    for kind in ("verack", "ready"):
        wire = record(f"{kind} {{}}")
        lines.extend((f'test "protoc {kind}" {{',
                      f"    assert encode_{kind}() == {wire}", "}", ""))
    routed = record("request_id: 1 " + text_version(baseline()))
    lines.extend(('test "protoc explicit nonzero request route rejected" {',
                  f"    assert decode_message({routed}).is_none()", "}", ""))
    count = len(valid) + len(negatives) + 3

    with tempfile.TemporaryDirectory(prefix="kaspa-blood-peer-handshake-") as tmp:
        root = Path(tmp)
        package = root / "pkg"
        package.mkdir()
        for f in HERE.glob("*.blood"):
            shutil.copyfile(f, package / f.name)
        (package / "oracle_generated.blood").write_text("\n".join(lines), encoding="utf-8")
        print(f"{count} independent protoc vectors, plus checked-in static tests", flush=True)
        print(subprocess.check_output([protoc, "--version"], text=True).strip(), flush=True)
        env = dict(os.environ, BLOOD_NO_VERDICT_CACHE="1", BLOOD_OFFLINE="1")
        cmd = [blood, "--db", str(root / "db")]
        steps = [["check", "."], ["lint", "."], ["test", ".", "--engine", "vm"]]
        if args.native:
            steps.append(["test", ".", "--engine", "native"])
        for step in steps:
            subprocess.run(cmd + step, cwd=package, env=env, check=True)


if __name__ == "__main__":
    main()
