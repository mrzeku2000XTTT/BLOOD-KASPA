#!/usr/bin/env python3
"""Write Blood encodings of the seven changed row-695 state shards.

The rows come from the public Custom450 archive. This does not raise the score.
"""
import argparse
import hashlib
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
PORT = HERE.parent
PINS = {
    19: "22bece3b3aca4bed4ab6295271c3dd1a01060db92e33e595faeca6d5173800aa",
    22: "493d09615e7f0f0b69850c25032b9bd8c349465c20db5e8c720b9f30b22c82f4",
    26: "cb838441261fdaf1f1d660a92108d6caa6bd6fdfaa18eaefe75844dbd3a4be97",
    28: "e75172abc385cc92822089cf2dec61c67c55899afee346a02fbf0068d5be6f9d",
    30: "ee18a80530c50c77d6b2e99a11c6f60f4797447d199b541b17bca337785c6cb9",
    42: "56cfe917846248d071fe084ae762c8d4de76b6e93901e8febc21272c1b272a36",
    44: "14a9021a230ba28c0e99cdfd7bc3627133aab372f554c3bf6e20f63ac8f8677f",
}
IMAGES = {
    19: "4a5bc3b2c8604fc6389276bd46479f7972dee6027f7553e48502c85bb69bc706",
    22: "42a71954592431eee1aa75120fccd5d6c0cb9f6ce1cc2f35a5287240900f4d78",
    26: "8188a70262e1999a07900e0d6e0b182f01a1c8619676df15ada30e5503ce5ba2",
    28: "d71d0fddd9805a39490ebe151bb846b457c9a6310df317b49efeb6a6e342acae",
    30: "855f2597024126aa297013c58e360a426b5ea8b704e5773f98a647013d8c55a4",
    42: "fd487854673f60b8a4b5ca22a8233b70e49f0da36675359d2e13e04307fee976",
    44: "4e9c7800aa90712062c0774015f8d918ea3d1e58bb0fcd66ca7d2c01ba53f3fe",
}


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def pairs(rows):
    return sorted(rows.items())


def emit_rows(name, rows):
    lines = [f"priv fn {name}() -> Vec<Row> {{", "    let rows: Vec<Row> = ["]
    for key, value in pairs(rows):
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
    built = prior.source(args.repo, args.reference)
    old = codec.groups(built["rows"][691])
    new = codec.groups(built["rows"][695])
    lines = [
        "// Blood encoding of the seven state shards changed by row 695.",
        "// Each object advances that shard from revision 0 to revision 1.",
        "namespace kaspa.nonzero_append_image",
        "",
    ]
    for slot in PINS:
        if old[slot] == new[slot]:
            raise SystemExit(f"shard {slot} did not change")
        obj, after = codec.bundle(old[slot], new[slot], 0, 1)
        digest = hashlib.sha256(obj).hexdigest()
        image = hashlib.sha256(after).hexdigest()
        if digest != PINS[slot] or image != IMAGES[slot]:
            raise SystemExit(f"shard {slot} {digest} {image}")
        lines += emit_rows(f"shard_{slot}_old", old[slot])
        lines += emit_rows(f"shard_{slot}_new", new[slot])
        lines += [
            f"pub fn shard_{slot}_object() -> Vec<u8> {{",
            f"    redo(shard_{slot}_old(), shard_{slot}_new(), 0, 1)",
            "}",
            "",
            f'test "shard {slot} object matches the byte oracle" {{',
            f'    assert std.crypto.sha256(shard_{slot}_object()).eq(hx(b"{digest}"))',
            "}",
            "",
        ]
        print(f"shard {slot} rows {len(old[slot])}->{len(new[slot])} object {digest}")
    (HERE / "shards.blood").write_bytes(("\n".join(lines)).encode())
    print("wrote shards.blood")


if __name__ == "__main__":
    main()
