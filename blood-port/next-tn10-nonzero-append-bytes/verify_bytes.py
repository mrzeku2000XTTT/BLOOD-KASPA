#!/usr/bin/env python3
"""Byte oracle for the post-26 append of original row 695.

Rebuilds the published 64 revision-0 state shards and both selected-chain
maps from the archive rows, then encodes only the seven shards whose UTXO
rows change and the two map objects for the three-operation append. The
seven-operation walk from row 692 is not encoded. This does not run Blood,
write a data directory, or raise the parity score. The fixture skips proof
of work. There is no current authority.
"""
import argparse, hashlib, importlib.util, json, struct, zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
PORT = HERE.parent
ARCHIVE = "b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970"
MANIFEST_692 = "d532b50dd3cb3e0af907c37df960559f5febeba9bd0b007349854cb127580982"
MANIFEST_691 = "2ebb13b40052977b8d0c39ce9a2c8734442bfd696a5c9326a5fd835ec7f6b8b1"
ROOT_691 = "e43a9b9d0da32c5c445b8b22ff56647b021c179ce2f1b6dff974a3b4fa45a022"
ROOT_695 = "bc200127f74e8ffbda9d3567a8bdf380bdc04e5614cfed2d13512117be585812"
TIP_692 = "af2784b2fa5f17b3ec80a5e8950c180b637146727f9057d65adf7993737bbb15"
TIP_691 = "b221a50c0b328911a37f0b776dcae610db3bf3340922164b74c0e3e390d617a5"
TIP_695 = "c490e1883e118a260ba4f9a761f6c237156d574199373125315837010d489eb8"
SEQ_695 = "ca6d9bbabc8f098501efff6ebc2fb3c5db60bbcdc9f5f5c3b0d78ac98989bd9d"
SHARDS = (19, 22, 26, 28, 30, 42, 44)
EXPECT_COUNTS = {
    19: (2, 0), 22: (4, 0), 26: (4, 0), 28: (0, 1),
    30: (0, 2), 42: (0, 1), 44: (2, 0),
}
FORWARD_692 = ("82df369a65b028f0d917b65eccb95a2f65b4d751ed3052541f3b0e11051c8fd0", 11078)
FORWARD_691 = ("891d4aaeb12bb6ef2e6c2c82f1edb3f83ff0154e2dbfb5146febb29246c0102c", 33438)
REVERSE_692 = ("7f1a8ef1e3d1429cabd23046e1683178b45fa1c161ab8c4df1541d708e1f3fe7", 11063)
REVERSE_691 = ("e9286cf7c265a5dc6e798336dbb5aacbfe4f7ea228ab5b83c83d8582d858f935", 33393)

H = lambda b: hashlib.sha256(b).digest()
q = lambda n, w=8: int(n).to_bytes(w, "little")


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def crc(data):
    return q(zlib.crc32(data) & 0xFFFFFFFF, 4)


def seal(data):
    return data + crc(data)


def emit(rows):
    return b"".join(q(len(k), 2) + q(len(v), 4) + k + v for k, v in sorted(rows.items()))


def image(rows, rev):
    return seal(b"KBP10DB!" + b"\x01" + q(rev) + q(len(rows), 4) + emit(rows))


def wal(before, after, old, new, rev):
    header = seal(b"KBPWAL01" + q(rev - 1 if rev else 0) + crc(before[:-4]))
    if rev == 0:
        return header
    removed = {k: v for k, v in old.items() if new.get(k) != v}
    added = {k: v for k, v in new.items() if old.get(k) != v}
    body = (
        q(rev - 1) + q(rev) + crc(before[:-4]) + crc(after[:-4])
        + q(len(removed), 2) + q(len(added), 2) + q(len(after), 4)
        + emit(removed) + emit(added) + after
    )
    frame = seal(seal(b"FRM1" + q(len(body), 4)) + body)
    return header + bytes(y for x in frame for y in (0xA0 | (x >> 4), 0xA0 | (x & 15)))


def bundle(old, new, base_rev, next_rev):
    before = image(old, base_rev)
    after = image(new, next_rev)
    log = wal(before, after, old, new, next_rev)
    obj = b"KBBREDO1" + q(len(before), 4) + q(len(log), 4) + before + log
    return obj, after


def groups(rows):
    out = [{} for _ in range(64)]
    for row in rows:
        index = row["index"]
        tx = bytes.fromhex(row["id"])
        script = bytes.fromhex(row["script"])
        width = max(1, (index.bit_length() + 7) // 8)
        key = b"\x1b" + tx + q(index, width)
        value = struct.pack("<QHQ", row["value"], row["version"], len(script))
        value += script + struct.pack("<QB", row["daa"], int(row["coinbase"])) + b"\x00"
        slot = tx[0] >> 2
        if key in out[slot]:
            raise SystemExit(f"duplicate key in shard {slot}")
        out[slot][key] = value
    return out


def forward_map(hashes, highest):
    rows = {b"\x14" + q(i): blob for i, blob in enumerate(hashes)}
    rows[b"\x16"] = q(highest)
    return rows


def reverse_map(hashes):
    return {b"\x15" + blob: q(i) for i, blob in enumerate(hashes)}


def manifest(rev, row, ident, root, sequence, count, previous, descriptors):
    raw = b"KBBIDX64" + q(rev) + q(row) + ident + root + sequence + q(count) + previous
    raw += b"".join(descriptors)
    if len(raw) != 3104:
        raise SystemExit(f"manifest prefix {len(raw)}")
    raw += H(raw)
    if len(raw) != 3136:
        raise SystemExit(f"manifest {len(raw)}")
    return raw


def descriptor(rev, count, obj):
    return q(rev) + q(count, 2) + H(obj) + q(len(obj), 4)


def prove(repo, reference):
    prior = load(repo / "next-tn10-nonzero-selected-reorg" / "reference.py", "nonzero_selected_reference")
    archive = reference / "testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz"
    archive_sha = hashlib.sha256(archive.read_bytes()).hexdigest()
    if archive_sha != ARCHIVE:
        raise SystemExit(f"archive digest {archive_sha}")
    built = prior.source(repo, reference)
    ids, parents = built["ids"], built["parents"]
    if ids[692].hex() != TIP_692 or ids[691].hex() != TIP_691 or ids[695].hex() != TIP_695:
        raise SystemExit("tips")
    if len(built["rows"][691]) != 1164 or len(built["rows"][695]) != 1172:
        raise SystemExit("row counts")
    chain692 = prior.selected(ids, parents, 692, 692)["before"]
    chain691 = prior.selected(ids, parents, 691, 691)["before"]
    append = prior.selected(ids, parents, 691, 695)
    full = prior.selected(ids, parents, 692, 695)
    if len(chain692) != 234 or len(chain691) != 234 or len(append["after"]) != 235:
        raise SystemExit("selected lengths")
    if chain692[-1] != ids[692] or chain691[-1] != ids[691] or append["after"][-1] != ids[695]:
        raise SystemExit("selected tips")
    if append["after"][:-1] != chain691 or len(full["ops"]) != 7:
        raise SystemExit("append path")
    if full["removed"] != [ids[692]] or append["ops"] != [(2, 234, ids[695]), (3, 234, ids[695]), (4, 234, b"")]:
        raise SystemExit("ops")

    state691 = groups(built["rows"][691])
    state695 = groups(built["rows"][695])
    if groups(built["rows"][692]) != state691:
        raise SystemExit("691 and 692 physical rows differ")
    objects = []
    descriptors = []
    for slot, rows in enumerate(state691):
        obj, _ = bundle(rows, rows, 0, 0)
        objects.append(obj)
        descriptors.append(descriptor(0, len(rows), obj))
    if sum(len(obj) for obj in objects) != 122888:
        raise SystemExit("parent shard bytes")
    receipt_path = repo / "next-tn10-native-archive-reorg" / "independent-reorg-receipt.json"
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))["independentImmutablePhysicalFiles"]
    for obj in objects:
        name = "state-shard-" + H(obj).hex()
        item = receipt.get(name)
        if item is None or item["bytes"] != len(obj) or item["sha256"] != H(obj).hex():
            raise SystemExit(f"parent shard {name} is not in the published 26 receipt")
    header = built["a"]
    def ident(row):
        return ids[row]
    def root(row):
        return bytes.fromhex(header[row]["header"]["utxoCommitment"])
    def sequence(row):
        return bytes.fromhex(header[row]["header"]["acceptedIdMerkleRoot"])
    if root(691).hex() != ROOT_691 or root(692).hex() != ROOT_691 or root(695).hex() != ROOT_695:
        raise SystemExit("roots")
    if sequence(695).hex() != SEQ_695:
        raise SystemExit("declared sequence")
    man692 = manifest(0, 692, ident(692), root(692), sequence(692), 1164, bytes(32), descriptors)
    if H(man692).hex() != MANIFEST_692:
        raise SystemExit(f"692 manifest {H(man692).hex()}")
    man691 = manifest(1, 691, ident(691), root(691), sequence(691), 1164, H(man692), descriptors)
    if H(man691).hex() != MANIFEST_691:
        raise SystemExit(f"691 manifest {H(man691).hex()}")

    changed = []
    child_desc = []
    for slot, (old, new) in enumerate(zip(state691, state695)):
        if old == new:
            child_desc.append(descriptors[slot])
            continue
        removed = {k: v for k, v in old.items() if new.get(k) != v}
        added = {k: v for k, v in new.items() if old.get(k) != v}
        if EXPECT_COUNTS.get(slot) != (len(added), len(removed)):
            raise SystemExit(f"shard {slot} counts {len(added)} {len(removed)}")
        obj, after = bundle(old, new, 0, 1)
        if "state-shard-" + H(obj).hex() in receipt:
            raise SystemExit(f"changed shard {slot} collided with a published object")
        child_desc.append(descriptor(1, len(new), obj))
        changed.append({
            "index": slot,
            "adds": len(added),
            "removes": len(removed),
            "revision": 1,
            "object_sha256": H(obj).hex(),
            "object_bytes": len(obj),
            "image_sha256": H(after).hex(),
            "image_bytes": len(after),
        })
    if [item["index"] for item in changed] != list(SHARDS):
        raise SystemExit(f"changed shards {[item['index'] for item in changed]}")
    man695 = manifest(2, 695, ident(695), root(695), sequence(695), 1172, H(man691), child_desc)
    reused = 64 - len(changed)

    maps = {
        "forward692": forward_map(chain692, 233),
        "forward691": forward_map(chain691, 233),
        "forward695": forward_map(append["after"], 234),
        "reverse692": reverse_map(chain692),
        "reverse691": reverse_map(chain691),
        "reverse695": reverse_map(append["after"]),
    }
    published_maps = {
        "forward692": FORWARD_692,
        "forward691": FORWARD_691,
        "reverse692": REVERSE_692,
        "reverse691": REVERSE_691,
    }
    parent_maps = {}
    for name, rows in maps.items():
        if name.endswith("692"):
            obj, _ = bundle(rows, rows, 0, 0)
        elif name.endswith("691"):
            base = maps[name[:-3] + "692"]
            obj, _ = bundle(base, rows, 0, 1)
        else:
            continue
        parent_maps[name] = obj
        expect_sha, expect_len = published_maps[name]
        if H(obj).hex() != expect_sha or len(obj) != expect_len:
            raise SystemExit(f"{name} {H(obj).hex()} {len(obj)}")
    forward_removed = sum(maps["forward695"].get(k) != v for k, v in maps["forward691"].items())
    forward_added = sum(maps["forward691"].get(k) != v for k, v in maps["forward695"].items())
    reverse_removed = sum(maps["reverse695"].get(k) != v for k, v in maps["reverse691"].items())
    reverse_added = sum(maps["reverse691"].get(k) != v for k, v in maps["reverse695"].items())
    if (forward_removed, forward_added, reverse_removed, reverse_added) != (1, 2, 0, 1):
        raise SystemExit("map diff")
    forward_obj, forward_image = bundle(maps["forward691"], maps["forward695"], 1, 2)
    reverse_obj, reverse_image = bundle(maps["reverse691"], maps["reverse695"], 1, 2)
    if ids[692] in maps["forward695"].values() or ids[691] != maps["forward695"][b"\x14" + q(233)]:
        raise SystemExit("settled tip moved")

    report = {
        "native_blood_executed": False,
        "parity_score": 26,
        "parent_state_manifest": MANIFEST_691,
        "child_state_manifest": H(man695).hex(),
        "child_state_manifest_bytes": len(man695),
        "reused_shards": reused,
        "changed_shards": changed,
        "forward": {
            "revision": 2,
            "removes": forward_removed,
            "adds": forward_added,
            "object_sha256": H(forward_obj).hex(),
            "object_bytes": len(forward_obj),
            "image_sha256": H(forward_image).hex(),
        },
        "reverse": {
            "revision": 2,
            "removes": reverse_removed,
            "adds": reverse_added,
            "object_sha256": H(reverse_obj).hex(),
            "object_bytes": len(reverse_obj),
            "image_sha256": H(reverse_image).hex(),
        },
        "seven_operation_walk_encoded": False,
        "current_authorized": False,
        "skip_pow_archive": True,
    }
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=PORT)
    parser.add_argument("--reference", type=Path, required=True)
    args = parser.parse_args()
    report = prove(args.repo, args.reference)
    text = json.dumps(report, indent=2) + "\n"
    (HERE / "VERIFICATION.json").write_bytes(text.encode())
    child = report["child_state_manifest"]
    print(
        f"parent manifest {MANIFEST_691} reproduced; "
        f"695 manifest {child}; "
        f"{report['reused_shards']} shards reused; "
        f"7 changed; forward {report['forward']['object_sha256']}; "
        f"reverse {report['reverse']['object_sha256']}"
    )


if __name__ == "__main__":
    main()
