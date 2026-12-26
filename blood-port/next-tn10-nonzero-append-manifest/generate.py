#!/usr/bin/env python3
"""Write the Blood KBBIDX64 manifest for original row 695.

Shard digests come from the public Custom450 archive. Unchanged shards must
match the published revision-0 receipt. This does not raise the score.
"""
import argparse
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PORT = HERE.parent
CHILD = "fa3581e4d54bf30e6ead827c9b0f7a48afb7876b393a5e09b637abfda8bbe0e1"
PARENT = "2ebb13b40052977b8d0c39ce9a2c8734442bfd696a5c9326a5fd835ec7f6b8b1"
MANIFEST_692 = "d532b50dd3cb3e0af907c37df960559f5febeba9bd0b007349854cb127580982"
ROOT_691 = "e43a9b9d0da32c5c445b8b22ff56647b021c179ce2f1b6dff974a3b4fa45a022"
ROOT_695 = "bc200127f74e8ffbda9d3567a8bdf380bdc04e5614cfed2d13512117be585812"
TIP_695 = "c490e1883e118a260ba4f9a761f6c237156d574199373125315837010d489eb8"
SEQ_695 = "ca6d9bbabc8f098501efff6ebc2fb3c5db60bbcdc9f5f5c3b0d78ac98989bd9d"
PINS = {
    19: ("22bece3b3aca4bed4ab6295271c3dd1a01060db92e33e595faeca6d5173800aa", 7453, 2, 0),
    22: ("493d09615e7f0f0b69850c25032b9bd8c349465c20db5e8c720b9f30b22c82f4", 8575, 4, 0),
    26: ("cb838441261fdaf1f1d660a92108d6caa6bd6fdfaa18eaefe75844dbd3a4be97", 7351, 4, 0),
    28: ("e75172abc385cc92822089cf2dec61c67c55899afee346a02fbf0068d5be6f9d", 4495, 0, 1),
    30: ("ee18a80530c50c77d6b2e99a11c6f60f4797447d199b541b17bca337785c6cb9", 8473, 0, 2),
    42: ("56cfe917846248d071fe084ae762c8d4de76b6e93901e8febc21272c1b272a36", 6331, 0, 1),
    44: ("14a9021a230ba28c0e99cdfd7bc3627133aab372f554c3bf6e20f63ac8f8677f", 4087, 2, 0),
}


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def emit_blood(shards):
    lines = [
        "// Blood encoding of the row 695 KBBIDX64 state manifest.",
        "// Fifty-seven digests are the published revision-0 shard objects.",
        "// Seven digests are the row 695 revision-1 shard objects.",
        "namespace kaspa.nonzero_append_manifest",
        "",
        "pub struct Header {",
        "    pub revision: u64,",
        "    pub row: u64,",
        "    pub id: Vec<u8>,",
        "    pub root: Vec<u8>,",
        "    pub sequence: Vec<u8>,",
        "    pub count: u64,",
        "    pub previous: Vec<u8>,",
        "}",
        "",
        "pub struct Shard {",
        "    pub index: u64,",
        "    pub revision: u64,",
        "    pub count: u64,",
        "    pub digest: Vec<u8>,",
        "    pub length: u64,",
        "}",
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
        "priv fn get(bytes: [u8], at: u64, width: u64) -> u64 {",
        "    let n: u64 = 0",
        "    for i in 0..width {",
        "        n = n | (bytes[at + i].to_u64() << (8 * i))",
        "    }",
        "    n",
        "}",
        "",
        "priv fn all_zero(bytes: [u8]) -> bool {",
        "    for i in 0..bytes.len() {",
        "        if bytes[i] != 0 { return false }",
        "    }",
        "    true",
        "}",
        "",
        "pub fn encode(header: Header, shards: [Shard]) -> Option<Vec<u8>> {",
        "    if shards.len() != 64 { return .None }",
        "    if header.id.len() != 32 || header.root.len() != 32 || header.sequence.len() != 32 || header.previous.len() != 32 {",
        "        return .None",
        "    }",
        "    if header.count > 8192 { return .None }",
        "    if header.revision == 0 {",
        "        if !all_zero(header.previous) { return .None }",
        "    } else if all_zero(header.previous) {",
        "        return .None",
        "    }",
        "    let total: u64 = 0",
        "    for i in 0..64 {",
        "        if shards[i].index != i { return .None }",
        "        if shards[i].revision > header.revision { return .None }",
        "        if shards[i].count > 256 { return .None }",
        "        if shards[i].digest.len() != 32 { return .None }",
        "        if shards[i].length < 65 || shards[i].length > 8388608 { return .None }",
        "        total = total + shards[i].count",
        "    }",
        "    if total != header.count { return .None }",
        "    let a: Vec<u8> = []",
        "    a.push_bytes(b\"KBBIDX64\")",
        "    le(mut a, header.revision, 8)",
        "    le(mut a, header.row, 8)",
        "    a.push_bytes(header.id.clone())",
        "    a.push_bytes(header.root.clone())",
        "    a.push_bytes(header.sequence.clone())",
        "    le(mut a, header.count, 8)",
        "    a.push_bytes(header.previous.clone())",
        "    for i in 0..64 {",
        "        le(mut a, shards[i].revision, 8)",
        "        le(mut a, shards[i].count, 2)",
        "        let digest = shards[i].digest.clone()",
        "        a.push_bytes(digest)",
        "        le(mut a, shards[i].length, 4)",
        "    }",
        "    if a.len() != 3104 { return .None }",
        "    let dig = std.crypto.sha256(a)",
        "    a.push_bytes(dig)",
        "    if a.len() != 3136 { return .None }",
        "    .Some(move a)",
        "}",
        "",
        "pub fn child_header() -> Header {",
        "    Header {",
        f'        revision: 2, row: 695, id: hx(b"{TIP_695}"),',
        f'        root: hx(b"{ROOT_695}"),',
        f'        sequence: hx(b"{SEQ_695}"),',
        f'        count: 1172, previous: hx(b"{PARENT}"),',
        "    }",
        "}",
        "",
        "pub fn child_shards() -> Vec<Shard> {",
        "    let rows: Vec<Shard> = [",
    ]
    for shard in shards:
        note = ""
        if shard["revision"] == 1:
            note = " // revision 1, changed by row 695"
        lines.append(
            "        Shard {{ index: {index}, revision: {revision}, count: {count}, "
            'digest: hx(b"{digest}"), length: {length} }},{note}'.format(note=note, **shard)
        )
    lines += [
        "    ]",
        "    move rows",
        "}",
        "",
        "pub fn child_manifest() -> Option<Vec<u8>> {",
        "    encode(child_header(), child_shards())",
        "}",
        "",
        'test "row 695 manifest matches fa3581e4" {',
        "    let .Some(manifest) = child_manifest() else { assert false; return }",
        "    assert manifest.len() == 3136",
        '    assert manifest[0..8] == b"KBBIDX64"',
        "    assert get(manifest, 8, 8) == 2",
        "    assert get(manifest, 16, 8) == 695",
        f'    assert manifest[24..56].eq(hx(b"{TIP_695}"))',
        f'    assert manifest[56..88].eq(hx(b"{ROOT_695}"))',
        f'    assert manifest[88..120].eq(hx(b"{SEQ_695}"))',
        "    assert get(manifest, 120, 8) == 1172",
        f'    assert manifest[128..160].eq(hx(b"{PARENT}"))',
        "    let p = 160 + 46 * 19",
        "    assert get(manifest, p, 8) == 1",
        f'    assert manifest[p + 10..p + 42].eq(hx(b"{PINS[19][0]}"))',
        f"    assert get(manifest, p + 42, 4) == {PINS[19][1]}",
        "    assert std.crypto.sha256(manifest[0..3104]).eq(manifest[3104..3136])",
        f'    assert std.crypto.sha256(manifest).eq(hx(b"{CHILD}"))',
        "}",
        "",
        'test "seven shards advance and fifty-seven stay revision 0" {',
        "    let rows = child_shards()",
        "    let changed: u64 = 0",
        "    let reused: u64 = 0",
        "    let total: u64 = 0",
        "    for i in 0..rows.len() {",
        "        assert rows[i].index == i",
        "        total = total + rows[i].count",
        "        if rows[i].revision == 0 {",
        "            reused = reused + 1",
        "        } else {",
        "            changed = changed + 1",
        "            assert rows[i].revision == 1",
        "        }",
        "    }",
        "    assert changed == 7",
        "    assert reused == 57",
        "    assert total == 1172",
    ]
    for index, (digest, length, _adds, _removes) in PINS.items():
        lines.append(f"    assert rows[{index}].revision == 1")
        lines.append(f'    assert rows[{index}].digest.eq(hx(b"{digest}"))')
        lines.append(f"    assert rows[{index}].length == {length}")
    lines += [
        "}",
        "",
        'test "fewer than 64 shards is refused" {',
        "    let one: Vec<Shard> = [child_shards()[0].clone()]",
        "    assert encode(child_header(), one) is .None",
        "}",
        "",
        'test "a header count that is not the shard sum is refused" {',
        "    let header = child_header()",
        "    header.count = 1171",
        "    assert encode(header, child_shards()) is .None",
        "}",
        "",
        'test "a zero previous on revision 2 is refused" {',
        "    let header = child_header()",
        "    header.previous = Vec.filled(32, 0u8)",
        "    assert encode(header, child_shards()) is .None",
        "}",
        "",
        'test "a shard digest that is not 32 bytes is refused" {',
        "    let rows = child_shards()",
        '    rows[0].digest = hx(b"aa")',
        "    assert encode(child_header(), rows) is .None",
        "}",
        "",
        'test "a shard index that is not its position is refused" {',
        "    let rows = child_shards()",
        "    rows[0].index = 1",
        "    assert encode(child_header(), rows) is .None",
        "}",
        "",
        'test "a shard revision above the manifest revision is refused" {',
        "    let rows = child_shards()",
        "    rows[0].revision = 3",
        "    assert encode(child_header(), rows) is .None",
        "}",
        "",
        'test "a shard object shorter than 65 bytes is refused" {',
        "    let rows = child_shards()",
        "    rows[0].length = 64",
        "    assert encode(child_header(), rows) is .None",
        "}",
        "",
        'test "a flipped shard digest does not match fa3581e4" {',
        "    let rows = child_shards()",
        "    let digest = rows[19].digest.clone()",
        "    digest[0] = digest[0] ^ 1",
        "    rows[19].digest = move digest",
        "    let .Some(manifest) = encode(child_header(), rows) else { assert false; return }",
        f'    assert !(std.crypto.sha256(manifest).eq(hx(b"{CHILD}")))',
        "}",
        "",
        'test "the row 692 manifest as previous does not match fa3581e4" {',
        "    let header = child_header()",
        f'    header.previous = hx(b"{MANIFEST_692}")',
        "    let .Some(manifest) = encode(header, child_shards()) else { assert false; return }",
        f'    assert !(std.crypto.sha256(manifest).eq(hx(b"{CHILD}")))',
        "}",
        "",
    ]
    text = "\n".join(lines)
    if "\r" in text:
        raise SystemExit("generated CR")
    (HERE / "manifest.blood").write_bytes(text.encode())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=PORT)
    parser.add_argument("--reference", type=Path, required=True)
    args = parser.parse_args()
    codec = load(PORT / "next-tn10-nonzero-append-bytes" / "verify_bytes.py", "append_bytes")
    prior = load(args.repo / "next-tn10-nonzero-selected-reorg" / "reference.py", "nonzero_selected_reference")
    built = prior.source(args.repo, args.reference)
    ids = built["ids"]
    if ids[695].hex() != TIP_695:
        raise SystemExit("tip 695")
    header = built["a"]
    root = bytes.fromhex(header[695]["header"]["utxoCommitment"])
    sequence = bytes.fromhex(header[695]["header"]["acceptedIdMerkleRoot"])
    root691 = bytes.fromhex(header[691]["header"]["utxoCommitment"])
    if root.hex() != ROOT_695 or root691.hex() != ROOT_691 or sequence.hex() != SEQ_695:
        raise SystemExit("header commitments")
    state691 = codec.groups(built["rows"][691])
    state695 = codec.groups(built["rows"][695])
    if codec.groups(built["rows"][692]) != state691:
        raise SystemExit("691 and 692 physical rows differ")
    receipt_path = args.repo / "next-tn10-native-archive-reorg" / "independent-reorg-receipt.json"
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))["independentImmutablePhysicalFiles"]
    objects = []
    descriptors = []
    for rows in state691:
        obj, _after = codec.bundle(rows, rows, 0, 0)
        objects.append(obj)
        descriptors.append(codec.descriptor(0, len(rows), obj))
    if sum(len(obj) for obj in objects) != 122888:
        raise SystemExit("parent shard bytes")
    for obj in objects:
        name = "state-shard-" + codec.H(obj).hex()
        item = receipt.get(name)
        if item is None or item["bytes"] != len(obj) or item["sha256"] != codec.H(obj).hex():
            raise SystemExit(f"parent shard {name} is not in the published 26 receipt")
    sequence691 = bytes.fromhex(header[691]["header"]["acceptedIdMerkleRoot"])
    man692 = codec.manifest(0, 692, ids[692], root691, bytes.fromhex(header[692]["header"]["acceptedIdMerkleRoot"]), 1164, bytes(32), descriptors)
    if codec.H(man692).hex() != MANIFEST_692:
        raise SystemExit("692 manifest")
    man691 = codec.manifest(1, 691, ids[691], root691, sequence691, 1164, codec.H(man692), descriptors)
    if codec.H(man691).hex() != PARENT:
        raise SystemExit("691 manifest")
    shards = []
    child_desc = []
    changed = []
    for slot, (old, new) in enumerate(zip(state691, state695)):
        if len(old) > 256 or len(new) > 256:
            raise SystemExit(f"shard {slot} exceeds the manifest row bound")
        if old == new:
            if slot in PINS:
                raise SystemExit(f"shard {slot} was pinned as changed")
            obj = objects[slot]
            if len(obj) < 65:
                raise SystemExit(f"shard {slot} object length")
            child_desc.append(descriptors[slot])
            shards.append({
                "index": slot,
                "revision": 0,
                "count": len(old),
                "digest": codec.H(obj).hex(),
                "length": len(obj),
            })
            continue
        added = sum(old.get(key) != value for key, value in new.items())
        removed = sum(new.get(key) != value for key, value in old.items())
        pin = PINS.get(slot)
        if pin is None or pin[2] != added or pin[3] != removed:
            raise SystemExit(f"shard {slot} counts {added} {removed}")
        obj, _after = codec.bundle(old, new, 0, 1)
        digest = codec.H(obj).hex()
        if digest != pin[0] or len(obj) != pin[1]:
            raise SystemExit(f"shard {slot} object {digest} {len(obj)}")
        if "state-shard-" + digest in receipt:
            raise SystemExit(f"changed shard {slot} collided with a published object")
        if len(new) != len(old) + added - removed:
            raise SystemExit(f"shard {slot} row count")
        child_desc.append(codec.descriptor(1, len(new), obj))
        shards.append({
            "index": slot,
            "revision": 1,
            "count": len(new),
            "digest": digest,
            "length": len(obj),
        })
        changed.append(slot)
    if changed != list(PINS):
        raise SystemExit(f"changed shards {changed}")
    if sum(item["count"] for item in shards) != 1172:
        raise SystemExit("child row count")
    man695 = codec.manifest(2, 695, ids[695], root, sequence, 1172, codec.H(man691), child_desc)
    if len(man695) != 3136 or codec.H(man695).hex() != CHILD:
        raise SystemExit(f"695 manifest {codec.H(man695).hex()}")
    if sum(item["revision"] == 0 for item in shards) != 57:
        raise SystemExit("reused shards")
    emit_blood(shards)
    print(f"manifest {CHILD} wrote manifest.blood; 57 revision 0; changed {changed}")


if __name__ == "__main__":
    main()
