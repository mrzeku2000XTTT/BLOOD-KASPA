#!/usr/bin/env python3
"""Independent offline protoc/header hashing oracle using archived public source fixtures."""
import argparse
import hashlib
import itertools
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
PORT = HERE.parent
ROOT = PORT.parent
SCHEMA = ROOT / "protocol" / "p2p" / "proto"
SNAPSHOTS = ["package.blood", "header.blood", "hash.blood", "parse.blood"]


def snapshot_manifest():
    lines = []
    for filename in sorted(SNAPSHOTS):
        source = PORT / "header-parser" / filename
        copied = HERE / "deps" / "header-parser" / filename
        original = source.read_bytes()
        if copied.read_bytes() != original:
            raise RuntimeError(f"snapshot differs from {source}")
        lines.append(f"{hashlib.sha256(original).hexdigest()}  deps/header-parser/{filename}  ../header-parser/{filename}")
    return "\n".join(lines) + "\n"


def parse_preimage(raw):
    i = 0

    def take(n):
        nonlocal i
        if n > len(raw) - i:
            raise ValueError("truncated source preimage")
        value = raw[i:i+n]
        i += n
        return value

    def u(n):
        return int.from_bytes(take(n), "little")

    version = u(2)
    levels = []
    for _ in range(u(8)):
        levels.append([take(32) for _ in range(u(8))])
    out = dict(version=version, levels=levels, merkle=take(32), accepted=take(32),
               commitment=take(32), timestamp=u(8), bits=u(4), nonce=u(8),
               daa=u(8), blue=u(8), work=take(u(8)), pruning=take(32))
    if i != len(raw):
        raise ValueError("trailing archived source preimage")
    return out


def make_preimage(h):
    """Independent canonical serializer (not protobuf)."""
    pieces = [struct.pack("<HQ", h["version"], len(h["levels"]))]
    for level in h["levels"]:
        pieces += [struct.pack("<Q", len(level)), *level]
    work = h["work"].lstrip(b"\x00")
    pieces += [h["merkle"], h["accepted"], h["commitment"],
               struct.pack("<QIQQQQ", h["timestamp"], h["bits"], h["nonce"],
                           h["daa"], h["blue"], len(work)), work, h["pruning"]]
    return b"".join(pieces)


def quote(raw):
    return '"' + "".join(f"\\{b:03o}" for b in raw) + '"'


def hash_text(name, raw):
    return f"{name} {{ bytes: {quote(raw)} }}"


def header_text(h):
    # Python groupby independently derives cumulative compressed runs.
    out = [f"version: {h['version']}", f"timestamp: {h['timestamp']}", f"bits: {h['bits']}",
           f"nonce: {h['nonce']}", f"daaScore: {h['daa']}", f"blueScore: {h['blue']}",
           f"blueWork: {quote(h['work'])}",
           hash_text("hashMerkleRoot", h["merkle"]),
           hash_text("acceptedIdMerkleRoot", h["accepted"]),
           hash_text("utxoCommitment", h["commitment"]), hash_text("pruningPoint", h["pruning"])]
    cumulative = 0
    for level, group in itertools.groupby(h["levels"]):
        cumulative += sum(1 for _ in group)
        out.append("parents { cumulativeLevel: %d %s }" %
                   (cumulative, " ".join(hash_text("parentHashes", v) for v in level)))
    return " ".join(out)


def digest(raw):
    return hashlib.blake2b(raw, key=b"BlockHash", digest_size=32).digest()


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
    if (HERE/"SNAPSHOTS.sha256").read_text() != snapshot_manifest():
        raise RuntimeError("snapshot hash record changed")
    print("Verified four exact header parser/hash source + manifest snapshots", flush=True)

    def pack(typ, text):
        return subprocess.check_output(
            [protoc, f"-I{SCHEMA}", f"--encode=protowire.{typ}", "p2p.proto"],
            input=text.encode("ascii"))

    lines = ["namespace kaspa.peerheader", ""]
    n = 0

    def add_fixture(name, h, raw, expected, advertised=None):
        nonlocal n
        assert make_preimage(h) == raw, name
        assert digest(raw) == expected, name
        wire = pack("BlockHeader", header_text(h))
        lines.extend((f'test "{name}" {{',
                      f"    let wire:Vec<u8>={list(wire)}",
                      f"    assert fixture(wire,{list(raw)},{list(expected)})"))
        if advertised is not None:
            assert advertised != expected
            lines.append(f"    assert !matches_header_hash(wire,{list(advertised)})")
        lines.extend(("}", ""))
        n += 1

    # Only archives with nonnegative signed-int64-compatible timestamp can be
    # represented by the pinned protobuf conversion.
    representable = 0
    excluded = 0
    for v in json.loads((PORT/"consensus-header/fixtures/header-vectors.json").read_text()):
        raw = bytes.fromhex(v["preimage_hex"])
        h = parse_preimage(raw)
        if h["timestamp"] > 2**63 - 1:
            excluded += 1
            continue
        add_fixture("protoc archived " + v["name"], h, raw, bytes.fromhex(v["blake2b_hash"]))
        representable += 1

    complete = []
    incomplete = 0
    for i,v in enumerate(json.loads((PORT/"live-header-fixtures/fixtures/expected-vectors.json").read_text())):
        raw = bytes.fromhex(v["preimage_hex"])
        h = parse_preimage(raw)
        advertised = bytes.fromhex(v["hash"])
        expected = digest(raw)
        if v.get("rejected_incomplete_projection", False):
            add_fixture(f"protoc TN10 incomplete projection {i}", h, raw, expected, advertised)
            incomplete += 1
        else:
            assert advertised == expected
            complete.append((h, advertised))
            add_fixture(f"protoc complete public TN10 header {i}", h, raw, advertised)

    zeros = bytes(32)
    synthetic = dict(version=65535, levels=[[b"a"*32,b"b"*32]]*3 + [[b"c"*32]]*2 + [[], []],
                     merkle=zeros, accepted=b"m"*32, commitment=b"u"*32,
                     timestamp=2**63-1, bits=2**32-1, nonce=2**64-1, daa=2**64-1,
                     blue=2**64-1, work=b"\x00\x00\x07", pruning=b"p"*32)
    raw = make_preimage(synthetic)
    add_fixture("protoc synthetic compressed runs and padded variable work", synthetic, raw, digest(raw))

    # Independent repeated BlockHeader assembly, preserving the archive order.
    batch = complete[:3]
    wire = pack("BlockHeadersMessage", " ".join("blockHeaders { "+header_text(h)+" }" for h,_ in batch))
    lines.extend(('test "protoc three complete TN10 header chunk" {',
                  f"    let wire:Vec<u8>={list(wire)}",
                  "    let .Some(headers)=decode_headers_chunk(wire) else { assert false; return }",
                  f"    assert headers.len()=={len(batch)}"))
    for i, (_, expected) in enumerate(batch):
        lines.append(f"    assert headers[{i}].hash=={list(expected)}")
    lines.extend(("}", ""))
    n += 1

    valid_roots = " ".join(hash_text(name, zeros) for name in
                          ("hashMerkleRoot","acceptedIdMerkleRoot","utxoCommitment","pruningPoint"))
    parent = hash_text("parentHashes", zeros)
    malformed = [
        valid_roots + " version: 65536",
        valid_roots + " timestamp: -1",
        valid_roots + " blueWork: " + quote(bytes(25)),
        valid_roots + " parents { cumulativeLevel: 256 " + parent + " }",
        valid_roots + " parents { cumulativeLevel: 0 " + parent + " }",
        valid_roots + " parents { cumulativeLevel: 1 " + parent + " } parents { cumulativeLevel: 2 " + parent + " }",
        " ".join(hash_text(name, zeros) for name in ("hashMerkleRoot","acceptedIdMerkleRoot","utxoCommitment")),
        hash_text("hashMerkleRoot",bytes(31)) + " " + " ".join(hash_text(name,zeros) for name in ("acceptedIdMerkleRoot","utxoCommitment","pruningPoint")),
        valid_roots + " parents { cumulativeLevel: 1 " + hash_text("parentHashes",bytes(33)) + " }",
    ]
    for i,text in enumerate(malformed):
        wire = pack("BlockHeader", text)
        lines.extend((f'test "protoc structurally malformed header {i}" {{',
                      f"    assert decode_header({list(wire)}).is_none()", "}", ""))
        n += 1

    print(f"{representable} archived representable canonical fixtures, {excluded} int64 timestamp-incompatible fixtures excluded", flush=True)
    print(f"{len(complete)} complete public TN10 headers, {incomplete} incomplete-projection negative advertised hashes", flush=True)
    print(f"{n} independently generated tests plus static suite", flush=True)
    print(subprocess.check_output([protoc,"--version"], text=True).strip(), flush=True)
    with tempfile.TemporaryDirectory(prefix="kaspa-blood-header-transport-") as tmp:
        workspace = Path(tmp) / "workspace"
        workspace.mkdir()
        shutil.copyfile(HERE/"workspace.blood", workspace/"workspace.blood")
        for subdir in ("transport", "deps/header-parser"):
            folder = workspace/subdir
            folder.mkdir(parents=True, exist_ok=True)
            for f in (HERE/subdir).glob("*.blood"):
                shutil.copyfile(f,folder/f.name)
        (workspace/"transport"/"oracle_generated.blood").write_text("\n".join(lines))
        cmd=[blood,"--db",str(Path(tmp)/"db")]
        env=dict(os.environ,BLOOD_OFFLINE="1",BLOOD_NO_VERDICT_CACHE="1")
        steps=[["check","."],["lint","."],["test",".","--engine","vm"]]
        if args.native:
            steps.append(["test",".","--engine","native"])
        for step in steps:
            subprocess.run(cmd+step,cwd=workspace,env=env,check=True)


if __name__=="__main__":
    main()
