#!/usr/bin/env python3
"""Offline protobuf and locator stepping oracles for pinned Kaspa sync subset."""
import argparse
import bisect
import os
from pathlib import Path
import random
import re
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCHEMA = ROOT / "protocol" / "p2p" / "proto"


def quote(raw):
    return '"' + "".join(f"\\{b:03o}" for b in raw) + '"'


def hash_text(field, raw):
    return f"{field} {{ bytes: {quote(raw)} }}"


def locator_oracle(scores, limit):
    """Step through a supplied selected-parent chain via independent bisect."""
    index = len(scores) - 1
    stride = 1
    out = []
    while True:
        out.append(index)
        if (limit and len(out) == limit) or index == 0:
            return out
        target = max(scores[0], scores[index] - stride)
        index = bisect.bisect_left(scores, target, 0, index + 1)
        stride *= 2


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--blood", required=True, type=Path)
    p.add_argument("--protoc", default=shutil.which("protoc") or shutil.which("vtkprotoc-pv5.13"))
    p.add_argument("--native", action="store_true")
    args = p.parse_args()
    blood = str(args.blood.resolve(strict=True))
    if not args.protoc:
        p.error("provide --protoc PATH")
    protoc = str(Path(args.protoc).resolve(strict=True))

    # Extract the public TN10 genesis hash directly from pinned Kaspa source.
    text = (ROOT / "consensus/core/src/config/genesis.rs").read_text()
    match = re.search(r"pub const TESTNET_GENESIS: GenesisBlock\s*=.*?hash: Hash::from_bytes\(\[(.*?)\]\)", text, re.S)
    if not match:
        raise RuntimeError("missing pinned testnet genesis hash")
    genesis = bytes(int(v, 16) for v in re.findall(r"0x[0-9a-fA-F]+", match[1]))
    if len(genesis) != 32:
        raise RuntimeError("testnet genesis hash length changed")

    # Read field number associations directly from exact envelope declaration.
    s = (SCHEMA / "messages.proto").read_text()
    fields = {typ: int(n) for typ, n in re.findall(r"\b(\w+)\s+\w+\s*=\s*(\d+)\s*;", s)}
    expected_tags = {
        "RequestHeadersMessage": 45, "RequestBlockLocatorMessage": 46,
        "BlockLocatorMessage": 5, "RequestRelayBlocksMessage": 10,
        "RequestNextHeadersMessage": 42, "DoneHeadersMessage": 43,
    }
    if any(fields.get(typ) != tag for typ, tag in expected_tags.items()):
        raise RuntimeError("source tag mapping changed")

    def pack(typ, body):
        return list(subprocess.check_output(
            [protoc, f"-I{SCHEMA}", f"--encode=protowire.{typ}", "p2p.proto"],
            input=body.encode("ascii")))

    lines = ["namespace kaspa.peersync", ""]
    nproto = 0
    nlocators = 0

    def fixture(typ, body, values):
        nonlocal nproto
        wire = pack(typ, body)
        lines.extend((f'test "protoc {typ} {nproto}" {{',
                      f"    assert fixture({fields[typ]}, {values}, {wire})", "}", ""))
        nproto += 1

    rand = random.Random(23010)
    A = rand.randbytes(32)
    B = rand.randbytes(32)
    for limit in (0, 1, 5, 127, 128, 255, 256, 16383, 16384, 65535, 2**32-1):
        high = genesis if limit % 2 == 0 else A
        fixture("RequestBlockLocatorMessage",
                f"{hash_text('highHash',high)} limit: {limit}",
                f".RequestBlockLocator(LocatorRequest {{high:{list(high)},limit:{limit}}})")
    for low, high in ((genesis, A), (A, genesis), (genesis, genesis), (A, B)):
        fixture("RequestHeadersMessage", hash_text("lowHash",low) + " " + hash_text("highHash",high),
                f".RequestHeaders(HeadersRequest {{low:{list(low)},high:{list(high)}}})")
    for typ, enum in (("BlockLocatorMessage", "BlockLocator"), ("RequestRelayBlocksMessage", "RequestRelayBlocks")):
        for hashes in ([], [genesis], [A, B, genesis], [genesis,A,genesis], [rand.randbytes(32) for _ in range(9)]):
            fixture(typ, " ".join(hash_text("hashes",h) for h in hashes),
                    f".{enum}({[list(h) for h in hashes]})")
    fixture("RequestNextHeadersMessage", "", ".RequestNextHeaders")
    fixture("DoneHeadersMessage", "", ".DoneHeaders")

    malformed = [
        ("RequestHeadersMessage", hash_text("lowHash", genesis)),
        ("RequestHeadersMessage", hash_text("lowHash", A)+hash_text("highHash", B[:-1])),
        ("RequestBlockLocatorMessage", "limit: 1"),
        ("RequestBlockLocatorMessage", hash_text("highHash", bytes(33))),
        ("BlockLocatorMessage", hash_text("hashes", bytes(31))),
        ("RequestRelayBlocksMessage", hash_text("hashes", bytes(33))),
    ]
    for typ, body in malformed:
        expected = pack(typ, body)
        lines.extend((f'test "protoc malformed domain width {nproto}" {{',
                      f"    assert decode_payload({fields[typ]}, {expected}).is_none()", "}", ""))
        nproto += 1

    cases = [([0], 0), (list(range(11)), 0), (list(range(11)), 3),
             ([0,10,20],0), ([100,1000,10000],0), ([100,1000,10000],2)]
    for i in range(20):
        scores = [rand.randrange(0, 1000)]
        for j in range(rand.randrange(1, 32)):
            scores.append(scores[-1] + rand.randrange(1, 10000))
        cases.append((scores, rand.randrange(0, 15)))

    for scores, limit in cases:
        chain = ", ".join(f"ChainEntry {{hash:test_hash({i}),blue_score:{score}}}" for i, score in enumerate(scores))
        expected = ", ".join(f"test_hash({i})" for i in locator_oracle(scores, limit))
        lines.extend((f'test "bisect locator oracle {nlocators}" {{',
                      f"    let chain:Vec<ChainEntry>=[{chain}]",
                      f"    let .Some(actual)=build_locator(chain,{limit}) else {{ assert false; return }}",
                      f"    let expected:Vec<Vec<u8>>=[{expected}]",
                      "    assert actual==expected", "}", ""))
        nlocators += 1

    print(f"TN10 public genesis {genesis.hex()}", flush=True)
    print(f"{nproto} independent protobuf vectors + {nlocators} bisect locator vectors, plus static suite", flush=True)
    print(subprocess.check_output([protoc, "--version"], text=True).strip(), flush=True)
    with tempfile.TemporaryDirectory(prefix="kaspa-blood-sync-") as tmp:
        root = Path(tmp)
        package = root / "pkg"
        package.mkdir()
        for f in HERE.glob("*.blood"):
            shutil.copyfile(f, package / f.name)
        (package / "oracle_generated.blood").write_text("\n".join(lines))
        cmd = [blood, "--db", str(root / "db")]
        env = dict(os.environ, BLOOD_OFFLINE="1", BLOOD_NO_VERDICT_CACHE="1")
        steps = [["check", "."], ["lint", "."], ["test", ".", "--engine", "vm"]]
        if args.native:
            steps.append(["test", ".", "--engine", "native"])
        for step in steps:
            subprocess.run(cmd + step, cwd=package, env=env, check=True)


if __name__ == "__main__":
    main()
