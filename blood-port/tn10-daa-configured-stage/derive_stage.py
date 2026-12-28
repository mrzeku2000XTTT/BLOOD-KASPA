#!/usr/bin/env python3
"""Opt-in configured DAA stage ledger.

Composes the verified PR140 475-file idle stage with the versioned successor
protocol and one added coinbase dependency. Canonical lab pins stay untouched.
"""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PORT = HERE.parent
BASE = PORT / "tn10-configured-native-idle-rpc" / "FINAL-STAGE-SHA256.txt"
PROTOCOL = PORT / "tn10-daa-rpc-successor" / "app" / "protocol.blood"
CANONICAL = PORT / "node-grpc-readonly-loopback" / "app" / "protocol.blood"
IDLE = PORT / "tn10-configured-native-idle-rpc" / "overlay" / "dual" / "state.blood"
HISTORICAL = PORT / "tn10-native-loopback-node" / "verify_integration.py"
HISTORICAL_STAGE = PORT / "tn10-native-loopback-node" / "STAGED-SHA256.txt"
OUT = HERE / "SUCCESSOR-STAGE-SHA256.txt"
PACKAGE_OUT = HERE / "rpc-lab-package.blood"

BASE_LEDGER = "c4be53773542eef90f8d24625d653e8768dacf98f1d6a614ecac32f5928a1f46"
PROTOCOL_SHA = "a8660ef821ccf91625ca0bb6a0b60bd23fbc03848d86bc4708392ac8d490e93b"
PACKAGE_SHA = "f3b990145795ab391b256da8651e5c20399405d95aabcead2917552917463665"
SUCCESSOR_LEDGER = "38fa77375ddd04838fba647f9938d986eb2f6f848df16ecf5eeef8480fa597ee"
OLD_PROTOCOL = "e992ae76cf8fd6f19310bc3605b2f1d8bc9046176659d2f7c06a287a0c1165ee"
OLD_PACKAGE = "ad4a6d9e60f0066bd0fae08523b12c2ed3e410757a65db32ba98c9d75c86cee7"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def package_bytes():
    names = (
        "kaspa_peer_block_delivery_driver",
        "kaspa_peer_sync_checkpoint",
        "kaspa_peer_message_stream",
        "kaspa_peer_block_body_transport",
        "kaspa_block_admission_queue",
        "kaspa_genesis_bootstrap",
        "kaspa_header_parser",
        "kaspa_txcodec",
        "kaspa_coinbase_reward",
    )
    fs = {"kaspa_peer_block_delivery_driver", "kaspa_peer_sync_checkpoint"}
    deps = []
    for name in names:
        item = 'Dep {name:"' + name + '"'
        if name in fs:
            item += ",caps:[.Fs]"
        item += "}"
        deps.append(item)
    rows = [
        'name:"kaspa_node_grpc_readonly_loopback"',
        'src:"."',
        "caps:[.Fs]",
        "deps:[" + ",".join(deps) + "]",
    ]
    return ("Package {\n " + ",\n ".join(rows) + "\n}\n").encode("ascii")


def compose():
    base = BASE.read_bytes()
    if sha(base) != BASE_LEDGER:
        raise SystemExit("idle stage ledger moved")
    protocol = PROTOCOL.read_bytes()
    if sha(protocol) != PROTOCOL_SHA:
        raise SystemExit("successor protocol bytes moved")
    if sha(CANONICAL.read_bytes()) != OLD_PROTOCOL:
        raise SystemExit("canonical protocol pin moved")
    package = package_bytes()
    if sha(package) != PACKAGE_SHA:
        raise SystemExit("generated package moved")
    idle = IDLE.read_text(encoding="utf-8")
    if "if field!=1016&&field!=1094{return .Unsupported}" not in idle:
        raise SystemExit("pre-peer gate moved")
    historical = HISTORICAL.read_text(encoding="utf-8")
    calls = [ln for ln in historical.splitlines() if "write_package(rl/'package.blood'" in ln]
    if len(calls) != 1 or "kaspa_coinbase_reward" in calls[0] or "kaspa_txcodec" not in calls[0]:
        raise SystemExit("historical rpc-lab generator moved")
    staged = HISTORICAL_STAGE.read_text(encoding="utf-8")
    if f"{OLD_PROTOCOL}  rpc-lab/protocol.blood" not in staged:
        raise SystemExit("historical protocol receipt moved")
    if f"{OLD_PACKAGE}  rpc-lab/package.blood" not in staged:
        raise SystemExit("historical package receipt moved")
    same = 0
    changed = []
    out = []
    for line in base.decode("ascii").splitlines():
        digest, rel = line.split("  ", 1)
        if rel == "rpc-lab/protocol.blood":
            digest = PROTOCOL_SHA
            changed.append(rel)
        elif rel == "rpc-lab/package.blood":
            digest = PACKAGE_SHA
            changed.append(rel)
        else:
            same += 1
        out.append(f"{digest}  {rel}\n")
    if same != 473 or changed != ["rpc-lab/package.blood", "rpc-lab/protocol.blood"]:
        raise SystemExit(f"unexpected edit {same} {changed}")
    text = "".join(out).encode("ascii")
    if sha(text) != SUCCESSOR_LEDGER:
        raise SystemExit("successor ledger mismatch " + sha(text))
    return text, package


def main():
    text, package = compose()
    if "--write" in sys.argv:
        OUT.write_bytes(text)
        PACKAGE_OUT.write_bytes(package)
    else:
        if OUT.read_bytes() != text or PACKAGE_OUT.read_bytes() != package:
            raise SystemExit("committed successor bytes differ")
    print("successor ledger", SUCCESSOR_LEDGER)
    print("unchanged", 473, "replaced rpc-lab/package.blood rpc-lab/protocol.blood")


if __name__ == "__main__":
    main()
