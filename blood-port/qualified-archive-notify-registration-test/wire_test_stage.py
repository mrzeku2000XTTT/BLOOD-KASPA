#!/usr/bin/env python3
"""Pin one additive registration test onto the unchanged source63 notification stage.

Reads the pinned package. Does not write that tree, launch Blood, or open a network.
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEST = HERE / "overlay" / "rpc-parity" / "notify_prepare_reduced_tests.blood"
KEY = "rpc-parity/notify_prepare_reduced_tests.blood"
PARENT_MANIFEST = "8fa4d41ae534a4ea91dd0d8c0c917bb13ba2a3eae2b20be453783d5a93727b4f"
PURE = "notification/PROPOSED-PURE-STAGE-SHA256.txt"
NATIVE = "notification/PROPOSED-NATIVE-STAGE-SHA256.txt"
PURE_SHA = "841275c53b0d1d7158be146c4df2dbcf8b2a18d70a11be9e35bde599e77d375c"
NATIVE_SHA = "c04d4056db8c5169873112ae3e284c8a29ec95bfee1cfef1838cdc70b9d756a6"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def parse(b):
    rows = {}
    for line in b.decode("utf-8").splitlines():
        h, n = line.split("  ", 1)
        if n in rows:
            raise SystemExit("duplicate stage row " + n)
        rows[n] = h
    return rows


def ledger(rows):
    return "".join(f"{rows[k]}  {k}\n" for k in sorted(rows)).encode()


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: wire_test_stage.py SOURCE63_DIR")
    root = Path(sys.argv[1])
    manifest = (root / "PACKAGE-SHA256.txt").read_bytes()
    if sha(manifest) != PARENT_MANIFEST:
        raise SystemExit("source63 manifest mismatch")
    test = TEST.read_bytes().replace(b"\r\n", b"\n")
    if b"\r" in test:
        raise SystemExit("test file must be LF")
    out = {"test_sha256": sha(test), "stages": {}}
    for name, pin, count in ((PURE, PURE_SHA, 483), (NATIVE, NATIVE_SHA, 486)):
        raw = (root / name).read_bytes()
        if sha(raw) != pin:
            raise SystemExit("stage pin mismatch " + name)
        rows = parse(raw)
        if len(rows) != count or KEY in rows:
            raise SystemExit("unexpected stage roster " + name)
        rows[KEY] = sha(test)
        body = ledger(rows)
        out["stages"][name] = {
            "before_files": count,
            "before_sha256": pin,
            "after_files": len(rows),
            "after_sha256": sha(body),
        }
    json.dump(out, sys.stdout, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
