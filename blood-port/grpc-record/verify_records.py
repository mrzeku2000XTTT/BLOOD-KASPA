#!/usr/bin/env python3
"""Independent offline gRPC record fixtures: Python struct and pinned protoc schemas."""
import argparse
import os
from pathlib import Path
import random
import shutil
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
SCHEMA = HERE.parents[1] / "protocol" / "p2p" / "proto"
MAX_P2P = 40 * 1024 * 1024


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--blood", required=True, type=Path)
    cli.add_argument("--protoc", default=shutil.which("protoc") or shutil.which("vtkprotoc-pv5.13"))
    cli.add_argument("--native", action="store_true",
                     help="also run native tests using the caller's installed Clang/linker")
    args = cli.parse_args()
    blood = str(args.blood.resolve(strict=True))
    if not args.protoc:
        cli.error("provide --protoc PATH")
    protoc = str(Path(args.protoc).resolve(strict=True))
    if not (SCHEMA / "messages.proto").is_file():
        cli.error("run from the pinned Kaspa checkout with the original proto files")
    # The expected record header comes only from Python struct, not Blood.
    rng = random.Random(23007)
    lengths = {0, 1, 2, 4, 5, 9, 127, 128, 255, 256, 257, 511, 1024, 16384, 65535, 65536}
    lengths.update(rng.randrange(3, 4096) for _ in range(5))
    lines = ["namespace kaspa.grpc_record", ""]
    for n in sorted(lengths):
        header = list(struct.pack(">BI", 0, n))
        lines.extend((f'test "struct header {n}" {{',
                      f"    assert ramp_fixture({n}, {header})", "}", ""))
    cases = len(lengths)

    # Header-only vectors at large lengths exercise the fourth byte
    # without allocating anything proportional to a declared body size.
    for n in (16777215, 16777216, MAX_P2P, MAX_P2P + 1, (1 << 32) - 1):
        header = list(struct.pack(">BI", 0, n))
        variant = "NeedMore" if n <= MAX_P2P else "TooLarge"
        expected = n + 5 if n <= MAX_P2P else n
        lines.extend((f'test "declared size {n}" {{',
                      f"    let .{variant}(value) = inspect_record({header}, 0, MAX_P2P_PAYLOAD) else {{ assert false; return }}",
                      f"    assert value == {expected}", "}", ""))
        cases += 1

    # No network traffic. protoc serializes real P2P keepalive messages using
    # the original .proto files and struct wraps the independent result.
    for kind in ("ping", "pong"):
        for nonce in (0, 1, 128, 150, 2**63, 2**64 - 1):
            payload = subprocess.run(
                [protoc, f"-I{SCHEMA}", "--encode=protowire.KaspadMessage", "messages.proto"],
                input=f"{kind} {{ nonce: {nonce} }}\n".encode("ascii"),
                check=True, stdout=subprocess.PIPE).stdout
            framed = struct.pack(">BI", 0, len(payload)) + payload
            lines.extend((f'test "protoc {kind} {nonce}" {{',
                          f"    assert fixture({list(payload)}, {list(framed)})", "}", ""))
            cases += 1

    with tempfile.TemporaryDirectory(prefix="kaspa-blood-grpc-record-") as tmp:
        root = Path(tmp)
        package = root / "src"
        package.mkdir()
        for f in HERE.glob("*.blood"):
            shutil.copyfile(f, package / f.name)
        (package / "oracle_generated.blood").write_text("\n".join(lines), encoding="utf-8")
        print(f"{cases} independent record vectors, plus static tests", flush=True)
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
