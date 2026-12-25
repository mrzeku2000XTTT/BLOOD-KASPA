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
FORWARD_OBJECT = "13acb9e975f4621a78d5b669a1f579d4644db50360fb3821b3f270d4cce4dbef"
REVERSE_OBJECT = "ebcb5691bfab1997e86ddffaaf7b24bb31f67b560fa67d1a352e8e383ec8dd37"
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


def wal(before, after, old, new, rev):
    header = b"KBPWAL01" + q(rev - 1 if rev else 0) + crc(before[:-4])
    header += crc(header)
    if rev == 0:
        return header
    removed = {k: v for k, v in old.items() if new.get(k) != v}
    added = {k: v for k, v in new.items() if old.get(k) != v}
    body = (
        q(rev - 1) + q(rev) + crc(before[:-4]) + crc(after[:-4])
        + q(len(removed), 2) + q(len(added), 2) + q(len(after), 4)
        + emit(removed) + emit(added) + after
    )
    head = b"FRM1" + q(len(body), 4)
    head += crc(head)
    frame = head + body
    frame += crc(frame)
    return header + bytes(y for x in frame for y in (0xA0 | (x >> 4), 0xA0 | (x & 15)))


def bundle(old, new, base_rev, next_rev):
    before = image(old, base_rev)
    after = image(new, next_rev)
    log = wal(before, after, old, new, next_rev)
    return b"KBBREDO1" + q(len(before), 4) + q(len(log), 4) + before + log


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
    base_hashes = hashes[:-1]
    forward_base = {b"\x14" + q(i): blob for i, blob in enumerate(base_hashes)}
    forward_base[b"\x16"] = q(233)
    reverse_base = {b"\x15" + blob: q(i) for i, blob in enumerate(base_hashes)}
    forward_object = bundle(forward_base, forward, 1, 2)
    reverse_object = bundle(reverse_base, reverse, 1, 2)
    if hashlib.sha256(forward_object).hexdigest() != FORWARD_OBJECT:
        raise SystemExit("forward object")
    if hashlib.sha256(reverse_object).hexdigest() != REVERSE_OBJECT:
        raise SystemExit("reverse object")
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
        "pub struct Batch { pub remove: Vec<Row>, pub add: Vec<Row> }",
        "",
        "priv fn copy_row(r: Row) -> Row {",
        "    Row { key: r.key.clone(), value: r.value.clone() }",
        "}",
        "",
        "priv fn prefix(n: u64) -> Vec<Vec<u8>> {",
        "    let all = chain()",
        "    let out: Vec<Vec<u8>> = []",
        "    for i in 0..n {",
        "        out.push(all[i].clone())",
        "    }",
        "    move out",
        "}",
        "",
        "priv fn forward_from(hashes: Vec<Vec<u8>>, highest: u64) -> Vec<Row> {",
        "    let rows: Vec<Row> = []",
        "    for i in 0..hashes.len() {",
        "        let key: Vec<u8> = [20]",
        "        le(mut key, i, 8)",
        "        rows.push(Row { key: move key, value: hashes[i].clone() })",
        "    }",
        "    let key: Vec<u8> = [22]",
        "    let value: Vec<u8> = []",
        "    le(mut value, highest, 8)",
        "    rows.push(Row { key: move key, value: move value })",
        "    rows.sort_by(order)",
        "    move rows",
        "}",
        "",
        "priv fn reverse_from(hashes: Vec<Vec<u8>>) -> Vec<Row> {",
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
        "priv fn diff(old: Vec<Row>, new: Vec<Row>) -> Batch {",
        "    let remove: Vec<Row> = []",
        "    let add: Vec<Row> = []",
        "    let i: u64 = 0",
        "    let j: u64 = 0",
        "    while i < old.len() && j < new.len() {",
        "        let o = order(copy_row(old[i]), copy_row(new[j]))",
        "        if o is .Less {",
        "            remove.push(copy_row(old[i]))",
        "            i += 1",
        "        } else if o is .Greater {",
        "            add.push(copy_row(new[j]))",
        "            j += 1",
        "        } else {",
        "            if !(old[i].value.eq(new[j].value)) {",
        "                remove.push(copy_row(old[i]))",
        "                add.push(copy_row(new[j]))",
        "            }",
        "            i += 1",
        "            j += 1",
        "        }",
        "    }",
        "    while i < old.len() {",
        "        remove.push(copy_row(old[i]))",
        "        i += 1",
        "    }",
        "    while j < new.len() {",
        "        add.push(copy_row(new[j]))",
        "        j += 1",
        "    }",
        "    Batch { remove: move remove, add: move add }",
        "}",
        "",
        "priv fn seal(data: Vec<u8>) -> Vec<u8> {",
        "    let out = data.clone()",
        "    let sum = std.hash.crc32(out).to_u64()",
        "    le(mut out, sum, 4)",
        "    move out",
        "}",
        "",
        "priv fn body_crc(image: [u8]) -> u64 {",
        "    std.hash.crc32(image[0..image.len() - 4]).to_u64()",
        "}",
        "",
        "priv fn physical(frame: [u8]) -> Vec<u8> {",
        "    let out: Vec<u8> = []",
        "    for i in 0..frame.len() {",
        "        let x = frame[i].to_u64()",
        "        out.push((160 | (x >> 4)).to_u8())",
        "        out.push((160 | (x & 15)).to_u8())",
        "    }",
        "    move out",
        "}",
        "",
        "priv fn redo(old: Vec<Row>, new: Vec<Row>, base_rev: u64, next_rev: u64) -> Vec<u8> {",
        "    let before = snapshot(old, base_rev)",
        "    let after = snapshot(new, next_rev)",
        "    let change = diff(old, new)",
        "    let header: Vec<u8> = []",
        "    header.push_bytes(b\"KBPWAL01\")",
        "    le(mut header, base_rev, 8)",
        "    le(mut header, body_crc(before), 4)",
        "    let sealed = seal(header)",
        "    let body: Vec<u8> = []",
        "    le(mut body, base_rev, 8)",
        "    le(mut body, next_rev, 8)",
        "    le(mut body, body_crc(before), 4)",
        "    le(mut body, body_crc(after), 4)",
        "    le(mut body, change.remove.len(), 2)",
        "    le(mut body, change.add.len(), 2)",
        "    le(mut body, after.len(), 4)",
        "    body.push_bytes(emit(change.remove))",
        "    body.push_bytes(emit(change.add))",
        "    body.push_bytes(after)",
        "    let head: Vec<u8> = []",
        "    head.push_bytes(b\"FRM1\")",
        "    le(mut head, body.len(), 4)",
        "    let whole: Vec<u8> = []",
        "    whole.push_bytes(seal(head))",
        "    whole.push_bytes(body)",
        "    let log: Vec<u8> = []",
        "    log.push_bytes(sealed)",
        "    log.push_bytes(physical(seal(whole)))",
        "    let out: Vec<u8> = []",
        "    out.push_bytes(b\"KBBREDO1\")",
        "    le(mut out, before.len(), 4)",
        "    le(mut out, log.len(), 4)",
        "    out.push_bytes(before)",
        "    out.push_bytes(log)",
        "    move out",
        "}",
        "",
        "pub fn forward_object() -> Vec<u8> {",
        "    redo(forward_from(prefix(234), 233), forward_from(chain(), 234), 1, 2)",
        "}",
        "",
        "pub fn reverse_object() -> Vec<u8> {",
        "    redo(reverse_from(prefix(234)), reverse_from(chain()), 1, 2)",
        "}",
        "",
        "test \"forward image matches the row 695 byte oracle\" {",
        f'    assert std.crypto.sha256(forward_image()).eq(hx(b"{FORWARD}"))',
        "}",
        "",
        "test \"reverse image matches the row 695 byte oracle\" {",
        f'    assert std.crypto.sha256(reverse_image()).eq(hx(b"{REVERSE}"))',
        "}",
        "",
        "test \"forward object matches the row 695 byte oracle\" {",
        f'    assert std.crypto.sha256(forward_object()).eq(hx(b"{FORWARD_OBJECT}"))',
        "}",
        "",
        "test \"reverse object matches the row 695 byte oracle\" {",
        f'    assert std.crypto.sha256(reverse_object()).eq(hx(b"{REVERSE_OBJECT}"))',
        "}",
        "",
    ]
    (HERE / "image.blood").write_bytes(("\n".join(lines)).encode())
    print(f"wrote image.blood chain {len(hashes)} forward {FORWARD} reverse {REVERSE}")


if __name__ == "__main__":
    main()
