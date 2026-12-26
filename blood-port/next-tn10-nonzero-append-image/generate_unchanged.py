#!/usr/bin/env python3
"""Write Blood encodings of the fifty-seven unchanged revision-0 shards.

Rows come from the public Custom450 archive at row 691. Each object is
bundle(rows, rows, 0, 0) from the byte oracle. The seven changed shards are
not rebuilt. This does not raise the score.
"""
import argparse
import hashlib
import importlib.util
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PORT = HERE.parent
CHANGED = (19, 22, 26, 28, 30, 42, 44)
SHARD = re.compile(
    r'Shard \{ index: (\d+), revision: (\d+), count: (\d+), '
    r'digest: hx\(b"([0-9a-f]{64})"\), length: (\d+) \}'
)


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def child_shards(text):
    found = []
    for match in SHARD.finditer(text):
        found.append({
            "index": int(match.group(1)),
            "revision": int(match.group(2)),
            "count": int(match.group(3)),
            "digest": match.group(4),
            "length": int(match.group(5)),
        })
    if [item["index"] for item in found] != list(range(64)):
        raise SystemExit(f"child_shards parsed {len(found)} rows")
    return found


def emit_entries(expect):
    lines = [
        "// Digest and length of every row 695 child_shards() entry.",
        "// The image package stays out of a blood-port workspace, so this is the",
        "// copy the native round trip checks. generate_unchanged.py refuses to",
        "// write the file unless each revision-0 object matches that entry.",
        "pub struct ShardPin {",
        "    pub index: u64,",
        "    pub revision: u64,",
        "    pub digest: Vec<u8>,",
        "    pub length: u64,",
        "}",
        "",
        "pub fn child_shard_entries() -> Vec<ShardPin> {",
        "    let rows: Vec<ShardPin> = [",
    ]
    for item in expect:
        lines.append(
            "        ShardPin {{ index: {index}, revision: {revision}, "
            'digest: hx(b"{digest}"), length: {length} }},'.format(**item)
        )
    lines += ["    ]", "    move rows", "}", ""]
    return lines


def emit_rows(name, rows):
    lines = [f"priv fn {name}() -> Vec<Row> {{", "    let rows: Vec<Row> = ["]
    for key, value in sorted(rows.items()):
        lines.append(f'        Row {{ key: hx(b"{key.hex()}"), value: hx(b"{value.hex()}") }},')
    lines += ["    ]", "    rows.sort_by(order)", "    move rows", "}", ""]
    return lines


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=PORT)
    parser.add_argument("--reference", type=Path, required=True)
    args = parser.parse_args()
    codec = load(PORT / "next-tn10-nonzero-append-bytes" / "verify_bytes.py", "append_bytes")
    prior = load(args.repo / "next-tn10-nonzero-selected-reorg" / "reference.py", "nonzero_selected_reference")
    manifest_path = args.repo / "next-tn10-nonzero-append-manifest" / "manifest.blood"
    expect = child_shards(manifest_path.read_text(encoding="utf-8"))
    built = prior.source(args.repo, args.reference)
    if len(built["rows"][691]) != 1164:
        raise SystemExit("row 691 count")
    state = codec.groups(built["rows"][691])
    if len(state) != 64:
        raise SystemExit("shard groups")
    receipt_path = args.repo / "next-tn10-native-archive-reorg" / "independent-reorg-receipt.json"
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))["independentImmutablePhysicalFiles"]
    lines = [
        "// Blood encoding of the fifty-seven unchanged row 691 state shards.",
        "// Each object is revision 0: the same rows on both sides, with no WAL frame.",
        "// Shards 19, 22, 26, 28, 30, 42, and 44 are the existing revision-1 objects.",
        "namespace kaspa.nonzero_append_image",
        "",
        "priv fn revision_zero(rows: Vec<Row>) -> Vec<u8> {",
        "    let before = snapshot(rows, 0)",
        "    let header: Vec<u8> = []",
        "    header.push_bytes(b\"KBPWAL01\")",
        "    le(mut header, 0, 8)",
        "    le(mut header, body_crc(before), 4)",
        "    let log = seal(header)",
        "    let out: Vec<u8> = []",
        "    out.push_bytes(b\"KBBREDO1\")",
        "    le(mut out, before.len(), 4)",
        "    le(mut out, log.len(), 4)",
        "    out.push_bytes(before)",
        "    out.push_bytes(log)",
        "    move out",
        "}",
        "",
    ]
    emitted = 0
    for slot, rows in enumerate(state):
        pinned = expect[slot]
        if slot in CHANGED:
            if pinned["revision"] != 1:
                raise SystemExit(f"shard {slot} is not revision 1 in child_shards")
            continue
        if pinned["revision"] != 0:
            raise SystemExit(f"shard {slot} revision {pinned['revision']}")
        if len(rows) != pinned["count"]:
            raise SystemExit(f"shard {slot} count {len(rows)} != {pinned['count']}")
        obj, _after = codec.bundle(rows, rows, 0, 0)
        digest = hashlib.sha256(obj).hexdigest()
        if digest != pinned["digest"] or len(obj) != pinned["length"]:
            raise SystemExit(f"shard {slot} {digest} {len(obj)} != {pinned['digest']} {pinned['length']}")
        name = "state-shard-" + digest
        item = receipt.get(name)
        if item is None or item["bytes"] != len(obj) or item["sha256"] != digest:
            raise SystemExit(f"shard {slot} is not the published revision-0 object")
        lines += emit_rows(f"shard_{slot}_rows", rows)
        lines += [
            f"pub fn shard_{slot}_object() -> Vec<u8> {{",
            f"    revision_zero(shard_{slot}_rows())",
            "}",
            "",
            f'test "shard {slot} revision 0 object matches child_shards" {{',
            f"    let obj = shard_{slot}_object()",
            f"    assert obj.len() == {len(obj)}",
            f'    assert std.crypto.sha256(obj).eq(hx(b"{digest}"))',
            "}",
            "",
        ]
        emitted += 1
        print(f"shard {slot} rows {len(rows)} object {digest} bytes {len(obj)}")
    if emitted != 57:
        raise SystemExit(f"emitted {emitted}")
    lines += emit_entries(expect)
    arm = []
    for slot in range(64):
        word = "if" if slot == 0 else "else if"
        arm.append(f"    {word} index == {slot} {{ shard_{slot}_object() }}")
    lines += [
        "pub fn shard_object(index: u64) -> Vec<u8> {",
        *arm,
        "    else {",
        "        let none: Vec<u8> = []",
        "        move none",
        "    }",
        "}",
        "",
    ]
    text = "\n".join(lines)
    if "\r" in text:
        raise SystemExit("cr")
    (HERE / "unchanged.blood").write_bytes(text.encode())
    print(f"wrote unchanged.blood functions {emitted}")


if __name__ == "__main__":
    main()
