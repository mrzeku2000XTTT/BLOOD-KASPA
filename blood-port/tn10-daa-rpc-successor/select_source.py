#!/usr/bin/env python3
"""Check the public DAA source selector.

Canonical historical files stay on their old digests. The configured stage
reads only the versioned successor protocol.
"""
import hashlib
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PORT = HERE.parent
ROOT = PORT.parent
SELECTOR = HERE / "SOURCE-SELECTOR.txt"
OLD_PROTOCOL = "e992ae76cf8fd6f19310bc3605b2f1d8bc9046176659d2f7c06a287a0c1165ee"
NEW_PROTOCOL = "a8660ef821ccf91625ca0bb6a0b60bd23fbc03848d86bc4708392ac8d490e93b"
LOOPBACK_PACKAGE = "2825f76266c3eca337b8dc02fcdf53ce1055417c151b545899312ebb0a02bdc2"
PARITY_PACKAGE = "89516261789e7f15eafe74b4e17aa48816fe95dc6c39bce5ce0345f2664ef309"
RUST_PACKAGE = "b3fc18d6e07222428313cb77a14954088e61ab5bff49e253f2c9560487975482"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(text, needle, label):
    if needle not in text:
        raise SystemExit(label)


def reject(text, needle, label):
    if needle in text:
        raise SystemExit(label)


def main():
    rows = []
    for line in SELECTOR.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        digest, rel = line.split("  ", 1)
        path = ROOT / rel
        if sha(path) != digest:
            raise SystemExit("selector mismatch " + rel)
        rows.append(rel)
    if len(rows) != 20:
        raise SystemExit("selector row count " + str(len(rows)))
    canonical = (PORT / "node-grpc-readonly-loopback" / "app" / "protocol.blood").read_text(encoding="utf-8")
    successor = (HERE / "app" / "protocol.blood").read_text(encoding="utf-8")
    require(canonical, "pub const MAX_MESSAGE:u64=4096", "canonical cap missing")
    require(successor, "pub const MAX_MESSAGE:u64=4096", "successor cap missing")
    require(canonical, "1025", "canonical GetBlock missing")
    require(successor, "1025", "successor GetBlock missing")
    require(successor, "if r.field==1096", "successor DAA handler missing")
    require(successor, "priv fn estimate_tn10", "successor estimate missing")
    reject(canonical, "priv fn estimate_tn10", "canonical protocol gained the DAA handler")
    reject(canonical, "kaspa_coinbase_reward", "canonical protocol names the new dependency")
    canon_pkg = (PORT / "node-grpc-readonly-loopback" / "app" / "package.blood").read_text(encoding="utf-8")
    next_pkg = (HERE / "app" / "package.blood").read_text(encoding="utf-8")
    reject(canon_pkg, "kaspa_coinbase_reward", "canonical package gained coinbase")
    require(next_pkg, 'Dep {name:"kaspa_coinbase_reward"}', "successor package lost coinbase")
    require(canon_pkg, 'Dep {name:"blood_kaspa_tx_hash_lab"}', "canonical tx lab dependency missing")
    staged_pkg = (PORT / "tn10-daa-configured-stage" / "rpc-lab-package.blood").read_text(encoding="utf-8")
    require(staged_pkg, 'Dep {name:"kaspa_txcodec"}', "staged txcodec dependency missing")
    require(staged_pkg, 'Dep {name:"kaspa_coinbase_reward"}', "staged coinbase dependency missing")
    require(staged_pkg, "caps:[.Fs]", "staged Fs capability missing")
    historical = (PORT / "tn10-native-loopback-node" / "verify_integration.py").read_text(encoding="utf-8")
    calls = [ln for ln in historical.splitlines() if "write_package(rl/'package.blood'" in ln]
    if len(calls) != 1 or "kaspa_coinbase_reward" in calls[0] or "kaspa_txcodec" not in calls[0]:
        raise SystemExit("historical rpc-lab generator moved")
    pins = {
        PORT / "tn10-native-loopback-node" / "SOURCE-SHA256.txt": LOOPBACK_PACKAGE + "  ../node-grpc-readonly-loopback/PACKAGE-SHA256.txt",
        PORT / "node-genesis-dual-service" / "SOURCE-SHA256.txt": PARITY_PACKAGE + "  ../node-rpc-genesis-parity/PACKAGE-SHA256.txt",
        PORT / "node-p2p-rpc-checkpoint-loopback" / "SOURCE-SHA256.txt": PARITY_PACKAGE + "  ../node-rpc-genesis-parity/PACKAGE-SHA256.txt",
        PORT / "receipt-qualified-index-rpc" / "RPC-SOURCE-SHA256.txt": OLD_PROTOCOL + "  node-grpc-readonly-loopback/app/protocol.blood",
        PORT / "tn10-native-loopback-node" / "STAGED-SHA256.txt": OLD_PROTOCOL + "  rpc-lab/protocol.blood",
        PORT / "node-rpc-genesis-parity" / "SOURCE-SHA256.txt": RUST_PACKAGE + "  ../node-rpc-rust-reference/PACKAGE-SHA256.txt",
        PORT / "node-rpc-rust-reference" / "SOURCE-SHA256.txt": LOOPBACK_PACKAGE + "  ../node-grpc-readonly-loopback/PACKAGE-SHA256.txt",
    }
    for path, needle in pins.items():
        if needle not in path.read_text(encoding="utf-8"):
            raise SystemExit("frozen pin missing " + path.name)
    idle = (PORT / "tn10-configured-native-idle-rpc" / "overlay" / "dual" / "state.blood").read_text(encoding="utf-8")
    require(idle, "if field!=1016&&field!=1094{return .Unsupported}", "pre-peer gate moved")
    parity = (HERE / "parity" / "parity_tests.blood").read_text(encoding="utf-8")
    require(parity, "forwarded TN10 DAA timestamp stays the genesis sample not a live estimate", "successor parity test missing")
    old_parity = (PORT / "node-rpc-genesis-parity" / "app" / "parity_tests.blood").read_text(encoding="utf-8")
    reject(old_parity, "forwarded TN10 DAA timestamp", "canonical parity test changed")
    stage = subprocess.run(
        [sys.executable, "-B", str(PORT / "tn10-daa-configured-stage" / "derive_stage.py")],
        check=False,
        capture_output=True,
        text=True,
    )
    if stage.returncode != 0:
        raise SystemExit(stage.stdout + stage.stderr)
    if NEW_PROTOCOL not in (PORT / "tn10-daa-configured-stage" / "SUCCESSOR-STAGE-SHA256.txt").read_text(encoding="utf-8"):
        raise SystemExit("configured ledger does not consume the successor protocol")
    if OLD_PROTOCOL in (PORT / "tn10-daa-configured-stage" / "SUCCESSOR-STAGE-SHA256.txt").read_text(encoding="utf-8"):
        raise SystemExit("configured ledger still names the historical protocol")
    print("selector", len(rows), "canonical", OLD_PROTOCOL[:12], "successor", NEW_PROTOCOL[:12])


if __name__ == "__main__":
    main()
