#!/usr/bin/env python3
"""Write the Blood image encoder and the original row 695 chain hashes.

The gzip is the public Custom450 fixture. This does not raise the score.
"""
import argparse
import gzip
import hashlib
import json
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPECT_ARCHIVE = "b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970"
FORWARD = "0121b7533b4378621d0f6115fbbfb3100b4da5b3bd5c4cbadd5315292ecfb4b8"
REVERSE = "526ef25bbeed267cc15912c5f7b03e945be01104bf61418679e1aa8ad9cc48aa"
q = lambda n, w=8: int(n).to_bytes(w, "little")


def chain(blocks):
    ids = [bytes.fromhex(block["header"]["hash"]) for block in blocks]
    index = {blob: i for i, blob in enumerate(ids)}
    parents = {}
    for i, block in enumerate(blocks):
        if i == 0:
            continue
        choices = [index[bytes.fromhex(item)] for item in block["header"]["parentsByLevel"][0]]
        parents[i] = max(choices, key=lambda j: (int(blocks[j]["header"]["blueWork"], 16), ids[j]))
    out = []
    cursor = 695
    while True:
        out.append(ids[cursor])
        if cursor not in parents:
            break
        cursor = parents[cursor]
    out.reverse()
    if len(out) != 235 or out[-1] != ids[695] or out[-2] != ids[691]:
        raise SystemExit("selected chain")
    return out


def crc(data):
    return q(zlib.crc32(data) & 0xFFFFFFFF, 4)


def emit(rows):
    return b"".join(q(len(k), 2) + q(len(v), 4) + k + v for k, v in sorted(rows.items()))


def image(rows, rev):
    body = b"KBP10DB!" + b"\x01" + q(rev) + q(len(rows), 4) + emit(rows)
    return body + crc(body)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reference", type=Path, required=True)
    args = parser.parse_args()
    archive = args.reference / "testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz"
    raw = archive.read_bytes()
    if hashlib.sha256(raw).hexdigest() != EXPECT_ARCHIVE:
        raise SystemExit("archive")
    with gzip.open(archive, "rt") as handle:
        next(handle)
        blocks = [json.loads(next(handle)) for _ in range(696)]
    hashes = chain(blocks)
    forward = {b"\x14" + q(i): blob for i, blob in enumerate(hashes)}
    forward[b"\x16"] = q(234)
    reverse = {b"\x15" + blob: q(i) for i, blob in enumerate(hashes)}
    if hashlib.sha256(image(forward, 2)).hexdigest() != FORWARD:
        raise SystemExit("forward image")
    if hashlib.sha256(image(reverse, 2)).hexdigest() != REVERSE:
        raise SystemExit("reverse image")
    lines = [
        "// Blood encoding of the row 695 selected-chain images.",
        "// Index keys stay below 256, and the sort is still bytewise.",
        "namespace kaspa.nonzero_append_image",
        "",
        "pub struct Row { pub key: Vec<u8>, pub value: Vec<u8> }",
        "",
        "priv fn nibble(c: u8) -> u8 {",
        "    if c >= 'a' {",
        "        return c - 'a' + 10",
        "    }",
        "    c - '0'",
        "}",
        "",
        "priv fn hx(s: [u8]) -> Vec<u8> {",
        "    let out: Vec<u8> = []",
        "    for i in 0..s.len() / 2 {",
        "        let hi = nibble(s[2 * i])",
        "        let lo = nibble(s[2 * i + 1])",
        "        out.push(hi * 16 + lo)",
        "    }",
        "    move out",
        "}",
        "",
        "priv fn le(mut a: Vec<u8>, n: u64, w: u64) {",
        "    for i in 0..w {",
        "        a.push(((n >> (8 * i)) & 255).to_u8())",
        "    }",
        "}",
        "",
        "priv fn order(a: Row, b: Row) -> std.Ordering {",
        "    let n = if a.key.len() < b.key.len() { a.key.len() } else { b.key.len() }",
        "    for i in 0..n {",
        "        if a.key[i] < b.key[i] { return .Less }",
        "        if a.key[i] > b.key[i] { return .Greater }",
        "    }",
        "    if a.key.len() < b.key.len() { .Less } else if a.key.len() > b.key.len() { .Greater } else { .Equal }",
        "}",
        "",
        "priv fn chain() -> Vec<Vec<u8>> {",
        "    let s: Vec<Vec<u8>> = [",
    ]
    for blob in hashes:
        lines.append(f'        hx(b"{blob.hex()}"),')
    lines += [
        "    ]",
        "    move s",
        "}",
        "",
        "priv fn emit(rows: [Row]) -> Vec<u8> {",
        "    let out: Vec<u8> = []",
        "    for r in rows {",
        "        le(mut out, r.key.len(), 2)",
        "        le(mut out, r.value.len(), 4)",
        "        out.push_bytes(r.key)",
        "        out.push_bytes(r.value)",
        "    }",
        "    move out",
        "}",
        "",
        "priv fn snapshot(rows: Vec<Row>, rev: u64) -> Vec<u8> {",
        "    let count = rows.len()",
        "    let body = emit(rows)",
        "    let out: Vec<u8> = []",
        "    out.push_bytes(b\"KBP10DB!\")",
        "    out.push(1)",
        "    le(mut out, rev, 8)",
        "    le(mut out, count, 4)",
        "    out.push_bytes(body)",
        "    let sum = std.hash.crc32(out).to_u64()",
        "    le(mut out, sum, 4)",
        "    move out",
        "}",
        "",
        "priv fn forward_rows() -> Vec<Row> {",
        "    let hashes = chain()",
        "    let rows: Vec<Row> = []",
        "    for i in 0..hashes.len() {",
        "        let key: Vec<u8> = [20]",
        "        le(mut key, i, 8)",
        "        rows.push(Row { key: move key, value: hashes[i].clone() })",
        "    }",
        "    let key: Vec<u8> = [22]",
        "    let value: Vec<u8> = []",
        "    le(mut value, 234, 8)",
        "    rows.push(Row { key: move key, value: move value })",
        "    rows.sort_by(order)",
        "    move rows",
        "}",
        "",
        "priv fn reverse_rows() -> Vec<Row> {",
        "    let hashes = chain()",
        "    let rows: Vec<Row> = []",
        "    for i in 0..hashes.len() {",
        "        let key: Vec<u8> = [21]",
        "        key.push_bytes(hashes[i])",
        "        let value: Vec<u8> = []",
        "        le(mut value, i, 8)",
        "        rows.push(Row { key: move key, value: move value })",
        "    }",
        "    rows.sort_by(order)",
        "    move rows",
        "}",
        "",
        "pub fn forward_image() -> Vec<u8> { snapshot(forward_rows(), 2) }",
        "pub fn reverse_image() -> Vec<u8> { snapshot(reverse_rows(), 2) }",
        "",
        "test \"forward image matches the row 695 byte oracle\" {",
        f'    assert std.crypto.sha256(forward_image()).eq(hx(b"{FORWARD}"))',
        "}",
        "",
        "test \"reverse image matches the row 695 byte oracle\" {",
        f'    assert std.crypto.sha256(reverse_image()).eq(hx(b"{REVERSE}"))',
        "}",
        "",
    ]
    (HERE / "image.blood").write_bytes(("\n".join(lines)).encode())
    print(f"wrote image.blood chain {len(hashes)} forward {FORWARD} reverse {REVERSE}")


if __name__ == "__main__":
    main()
