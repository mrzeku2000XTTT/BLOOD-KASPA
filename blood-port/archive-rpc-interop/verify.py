"""Build unmodified archival services from local Git objects and test them on loopback."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
from tempfile import TemporaryDirectory

from client import Schema, block_cases, daa_cases, verify_service

REPO = Path(__file__).resolve().parents[2]
BLOCK = "5d3f91220b5426b71ba4f757090c244ec0cd53e3"
DAA = "04910cd817902e16da3c85b4a87c9100656bd040"
REFERENCE = "2607c4629fe3eddad4e957247c6955358fc96e04"
PINS = {
    "rpc/grpc/core/proto/rpc.proto": "0527905aee91dd1f65615e2ab1147794d8f1a73f38f0989fafe23618a75dec06",
    "rpc/grpc/core/proto/messages.proto": "d94b75a4b67e7d087353869b94b79a48b503716a54be3edfc6707d344651a31e",
    "consensus/src/consensus/mod.rs": "4ac6d5b83a335dec49071886130e4abc01b4558fd64ac71449a0262b0403814d",
}


def reference_inputs(reference, root):
    for relative, digest in PINS.items():
        data = (reference / relative).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"expected Rusty Kaspa {REFERENCE} bytes for {relative}")
        (root / Path(relative).name).write_bytes(data)
    subprocess.run(["protoc", "--descriptor_set_out=rpc.pb", "--include_imports",
                    "messages.proto"], cwd=root, check=True, timeout=30)
    schema = Schema((root / "rpc.pb").read_bytes())
    source = (root / "mod.rs").read_text(encoding="utf-8")
    points = [(int(x), int(y)) for x, y in re.findall(
        r"DaaScoreTimestamp \{ daa_score: (\d+), timestamp: (\d+) \}", source)]
    if len(points) != 16 or points != sorted(points):
        raise ValueError("expected the ordered 16 pre-checkpoint points")
    return schema, points


def export(commit, package, dest):
    # Use committed bytes even on an autocrlf checkout. Never run a PR's Python helpers.
    data = subprocess.check_output(
        ["git", "--no-replace-objects", "-C", str(REPO), "archive", "--format=tar",
         f"{commit}:blood-port/{package}"], timeout=30, env={**os.environ, "GIT_NO_LAZY_FETCH": "1"})
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        archive.extractall(dest, filter="data")


def build(root, commit, package, entry):
    work = root / entry
    work.mkdir()
    export(commit, "peer-grpc-transport/pkg", work / "pkg")
    export(commit, package, work / "service")
    members = ["pkg/" + name for name in ("grpc", "http", "proto", "schedule", "tls", "tls/io", "verify")]
    if commit == BLOCK:
        export(commit, "header-parser", work / "header-parser")
        export(commit, "tn10-rpc-header-adapter", work / "adapter")
        members.extend(["header-parser", "adapter"])
    members.append("service")
    (work / "workspace.blood").write_text(
        'Workspace { members: %s, toolchain: "0.0.22" }\n' % json.dumps(members), encoding="ascii")
    binary = work / ("rpc.exe" if os.name == "nt" else "rpc")
    blood = os.environ.get("BLOOD_EXE") or shutil.which("blood")
    if not blood:
        raise RuntimeError("set BLOOD_EXE to the absolute path of Blood 0.0.22")
    env = {**os.environ, "BLOOD_TOOLCHAIN_AUTO": "0", "BLOOD_OFFLINE": "1", "BLOOD_NO_VERDICT_CACHE": "1"}
    subprocess.run([blood, "build", f"kaspa.{entry}.main", "--release", "-o", str(binary)],
                   cwd=work, env=env, check=True, timeout=600)
    return binary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", required=True, type=Path)
    parser.add_argument("--repeat", type=int, default=1, help="fresh server runs per binary")
    args = parser.parse_args()
    if args.repeat < 1:
        parser.error("--repeat must be positive")
    with TemporaryDirectory(prefix="rpc-interop-") as tmp:
        root = Path(tmp).resolve()
        schema, points = reference_inputs(args.reference, root)
        block = build(root, BLOCK, "tn10-getblock-full-header", "getblock_full_header")
        daa = build(root, DAA, "archival-daa-timestamp-estimate", "daa_timestamp_estimate")
        for index in range(args.repeat):
            print(f"Round {index + 1}/{args.repeat}", flush=True)
            verify_service(block, schema, block_cases(schema, block.parent / "adapter/fixtures"))
            verify_service(daa, schema, daa_cases(schema, points))


if __name__ == "__main__":
    main()
