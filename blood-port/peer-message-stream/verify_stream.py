#!/usr/bin/env python3
"""Offline oracle from pinned Kaspa protobuf schema, Python framing, and exact source snapshots."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
PORT = HERE.parent
SCHEMA = PORT.parent / "protocol" / "p2p" / "proto"
EXPECTED_DEPS = {
    "grpc-record": ["package.blood", "record.blood"],
    "peer-handshake": ["package.blood", "exchange.blood", "policy.blood", "wire.blood"],
    "p2p-codec": ["package.blood", "keepalive.blood"],
}


def snapshot_manifest():
    lines = []
    for name, files in sorted(EXPECTED_DEPS.items()):
        for filename in sorted(files):
            source = PORT / name / filename
            snapshot = HERE / "deps" / name / filename
            content = source.read_bytes()
            if content != snapshot.read_bytes():
                raise RuntimeError(f"source snapshot mismatch: {source} vs {snapshot}")
            lines.append(f"{hashlib.sha256(content).hexdigest()}  deps/{name}/{filename}  ../{name}/{filename}")
    return "\n".join(lines) + "\n"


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

    manifest = snapshot_manifest()
    if (HERE / "SNAPSHOTS.sha256").read_text() != manifest:
        raise RuntimeError("stored snapshot hashes do not match source and local bytes")
    print(f"Verified {sum(map(len,EXPECTED_DEPS.values()))} byte-identical dependency source/manifest snapshots", flush=True)

    proto = (SCHEMA / "messages.proto").read_text()
    payloads = re.search(r"oneof\s+payload\s*\{(.*?)\n\s*\}", proto, re.S)
    if not payloads:
        parser.error("pinned payload schema missing")
    fields = [(typ, name, int(tag)) for typ, name, tag in
              re.findall(r"\b(\w+)\s+(\w+)\s*=\s*(\d+)\s*;", payloads[1])]
    field_numbers = {tag for _, _, tag in fields}
    by_name = {name: (typ, tag) for typ, name, tag in fields}

    def pack(typ, file, body):
        return subprocess.check_output(
            [protoc, f"-I{SCHEMA}", f"--encode=protowire.{typ}", file],
            input=body.encode("ascii"))

    lines = ["namespace kaspa.peerstream", 'test "exact schema payload field census" {']
    for n in range(0, max(field_numbers) + 3):
        expected = str(n in field_numbers).lower()
        lines.append(f"    assert supported_payload({n}) == {expected}")
    lines.extend(("    assert !supported_payload(4294967295)", "}", ""))
    count = 1

    def fixture(name, payload_text, request_id, response_id, case):
        nonlocal count
        typ, field = by_name[name]
        inner = pack(typ, "p2p.proto", payload_text)
        text = f"request_id: {request_id} response_id: {response_id} {name} {{ {payload_text} }}"
        body = pack("KaspadMessage", "messages.proto", text)
        frame = struct.pack(">BI", 0, len(body)) + body
        lines.extend((f'test "protoc {case} {name} {field}" {{',
                      f"    assert fixture(msg({field},{list(inner)},{request_id},{response_id}),{list(body)},{list(frame)})",
                      "}", ""))
        count += 1

    for typ, name, tag in fields:
        request_id = 0 if tag % 3 == 0 else 2**32 - 1
        response_id = 0 if tag % 2 else 128 + tag
        fixture(name, "", request_id, response_id, "empty nested body")

    for name, content, request, response in [
        ("ping", "nonce: 150", 0, 0),
        ("pong", "nonce: 18446744073709551615", 0, 0),
        ("version", 'protocolVersion: 11 id: "abcdefghijklmnop" network: "kaspa-testnet-10" userAgent: "/offline/"', 0, 0),
        ("reject", 'reason: "offline fixture"', 8, 9),
        ("requestAddresses", "includeAllSubnetworks: true", 127, 0),
        ("requestBlockLocator", 'limit: 128 highHash { bytes: "abcdefghijklmnopqrstuvwxyz012345" }', 255, 65536),
        ("blockLocator", 'hashes { bytes: "abcdefghijklmnopqrstuvwxyz012345" }', 0, 1),
        ("requestHeaders", 'lowHash { bytes: "abcdefghijklmnopqrstuvwxyz012345" } highHash { bytes: "012345abcdefghijklmnopqrstuvwxyz" }', 4294967295, 0),
    ]:
        fixture(name, content, request, response, "populated nested body")

    # Run in a disposable workspace with no host or network grants.
    with tempfile.TemporaryDirectory(prefix="kaspa-blood-peerstream-") as tmp:
        workspace = Path(tmp) / "workspace"
        workspace.mkdir()
        for source in HERE.rglob("*.blood"):
            path = workspace / source.relative_to(HERE)
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, path)
        (workspace / "stream" / "oracle_generated.blood").write_text("\n".join(lines))
        print(f"{len(fields)} schema payload variants; {count} independently generated tests plus checked-in suite", flush=True)
        print(subprocess.check_output([protoc, "--version"], text=True).strip(), flush=True)
        cmd = [blood, "--db", str(Path(tmp) / "db")]
        env = dict(os.environ, BLOOD_OFFLINE="1", BLOOD_NO_VERDICT_CACHE="1")
        steps = [["check", "."], ["lint", "."], ["test", ".", "--engine", "vm"]]
        if args.native:
            steps.append(["test", ".", "--engine", "native"])
        for step in steps:
            subprocess.run(cmd + step, cwd=workspace, env=env, check=True)


if __name__ == "__main__":
    main()
