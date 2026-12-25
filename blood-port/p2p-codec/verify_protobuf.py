#!/usr/bin/env python3
"""Cross-check Blood against protoc applied to the checkout's actual P2P schema."""
import argparse
import os
from pathlib import Path
import random
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
SCHEMA = HERE.parents[1] / "protocol" / "p2p" / "proto"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--blood", required=True, type=Path)
    p.add_argument("--protoc", default=shutil.which("protoc") or shutil.which("vtkprotoc-pv5.13"))
    args = p.parse_args()
    if not args.protoc:
        p.error("supply --protoc PATH (a proto3-capable compiler)")
    blood = str(args.blood.resolve(strict=True))
    protoc = str(Path(args.protoc).resolve(strict=True))
    if not (SCHEMA / "messages.proto").is_file():
        p.error("run from the pinned checkout, with protocol/p2p/proto/messages.proto present")
    values = {0, 1, 127, 128, 150, (1 << 64) - 1}
    for shift in range(7, 64, 7):
        values.update(((1 << shift) - 1, 1 << shift, (1 << shift) + 1))
    rng = random.Random(230)
    values.update(rng.getrandbits(64) for _ in range(12))
    test_lines = ["namespace kaspa.p2pcodec", ""]
    cases = 0
    for kind in ("ping", "pong"):
        for n in sorted(values):
            encoded = subprocess.run(
                [protoc, f"-I{SCHEMA}", "--encode=protowire.KaspadMessage", "messages.proto"],
                input=f"{kind} {{ nonce: {n} }}\n".encode("ascii"), check=True,
                stdout=subprocess.PIPE,
            ).stdout
            flag = "true" if kind == "pong" else "false"
            test_lines.extend((f'test "protoc {kind} {n}" {{',
                               f"    assert vector({flag}, {n}, {list(encoded)})", "}", ""))
            cases += 1

    # Never write generated source or test caches into the user's checkout.
    with tempfile.TemporaryDirectory(prefix="kaspa-blood-p2p-") as tmp:
        root = Path(tmp)
        pkg = root / "pkg"
        pkg.mkdir()
        for f in HERE.glob("*.blood"):
            shutil.copyfile(f, pkg / f.name)
        (pkg / "oracle_tests.blood").write_text("\n".join(test_lines))
        print(f"{cases} independently encoded protoc vectors; static checks also included", flush=True)
        cmd = [blood, "--db", str(root / "db")]
        env = dict(os.environ, BLOOD_NO_VERDICT_CACHE="1")
        for verb in (["check", "."], ["lint", "."], ["test", ".", "--engine", "vm"]):
            subprocess.run(cmd + verb, cwd=pkg, check=True, env=env)


if __name__ == "__main__":
    main()
