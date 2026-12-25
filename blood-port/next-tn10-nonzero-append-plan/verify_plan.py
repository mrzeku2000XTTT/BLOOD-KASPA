#!/usr/bin/env python3
"""Selected-chain plan for appending original row 695 onto the post-26 tip.

The disk plan is the three-op append from row 691 to row 695. The
seven-op walk from row 692 deletes settled row 692 and rewrites row
691, so it is a refusal and is not the disk plan.

MuHash and chain walking stay in the existing selected-reorg modules.
This does not run Blood, write a data directory, or raise the parity
score. The original fixture skips proof of work. There is no current
authority.
"""
import argparse, hashlib, importlib.util, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PORT = HERE.parent
ARCHIVE = "b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970"
EXTENSION = "f3208999e0297d7aa1e32eea35634dfa60b2f5c60ad3faa389afcb2a90591d95"
FORWARD = "59b40b09484b7c388a149a2d36634281182949e022dedc14de458baedb1c7e9f"
ROOT_691 = "e43a9b9d0da32c5c445b8b22ff56647b021c179ce2f1b6dff974a3b4fa45a022"
ROOT_695 = "bc200127f74e8ffbda9d3567a8bdf380bdc04e5614cfed2d13512117be585812"
TIP_692 = "af2784b2fa5f17b3ec80a5e8950c180b637146727f9057d65adf7993737bbb15"
TIP_691 = "b221a50c0b328911a37f0b776dcae610db3bf3340922164b74c0e3e390d617a5"
TIP_695 = "c490e1883e118a260ba4f9a761f6c237156d574199373125315837010d489eb8"
SHARDS = {19, 22, 26, 28, 30, 42, 44}
REFUSAL = "deletes settled row 692 and rewrites row 691"


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def shard(row):
    # First tx-id byte shifted by 2, the same 64-way split as the archive store.
    return bytes.fromhex(row["id"])[0] >> 2


def shard_counts(adds, removes):
    counts = {}
    for kind, rows in (("adds", adds), ("removes", removes)):
        for row in rows:
            slot = counts.setdefault(shard(row), {"adds": 0, "removes": 0})
            slot[kind] += 1
    if set(counts) != SHARDS:
        raise SystemExit(f"changed shards {sorted(counts)}")
    return {str(key): counts[key] for key in sorted(counts)}


def op_hex(ops):
    return [[kind, index, blob.hex()] for kind, index, blob in ops]


def prove(repo, reference):
    prior = load(repo / "next-tn10-nonzero-selected-reorg" / "reference.py", "nonzero_selected_reference")
    archive = reference / "testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz"
    archive_sha = hashlib.sha256(archive.read_bytes()).hexdigest()
    if archive_sha != ARCHIVE:
        raise SystemExit(f"archive digest {archive_sha}")
    built = prior.source(repo, reference)
    ids, parents = built["ids"], built["parents"]
    tip692, tip691, tip695 = (bytes.fromhex(x) for x in (TIP_692, TIP_691, TIP_695))
    if ids[692] != tip692 or ids[691] != tip691 or ids[695] != tip695:
        raise SystemExit("tips")
    append = prior.selected(ids, parents, 691, 695)
    full = prior.selected(ids, parents, 692, 695)
    expect_append = [(2, 234, tip695), (3, 234, tip695), (4, 234, b"")]
    expect_full = [
        (0, 233, tip692), (1, 233, tip692),
        (2, 233, tip691), (3, 233, tip691),
        (2, 234, tip695), (3, 234, tip695),
        (4, 234, b""),
    ]
    if append["ops"] != expect_append or append["removed"] or append["added"] != [tip695]:
        raise SystemExit(f"append plan {op_hex(append['ops'])}")
    if len(append["before"]) != 234 or len(append["after"]) != 235:
        raise SystemExit("selected index length")
    if full["ops"] != expect_full or len(full["ops"]) != 7:
        raise SystemExit(f"full reorg {op_hex(full['ops'])}")
    if full["removed"] != [tip692] or full["added"] != [tip691, tip695]:
        raise SystemExit("692 to 695 path")
    ext = built["ext"]
    extension_sha = hashlib.sha256(ext).hexdigest()
    if len(ext) != 6144 or extension_sha != EXTENSION:
        raise SystemExit(f"extension {len(ext)} {extension_sha}")
    adds, removes = built["diffs"][2]
    forward = prior.p.diff_pin((adds, removes)).hex()
    if forward != FORWARD:
        raise SystemExit(f"forward diff {forward}")
    if built["steps"][691]["row_count"] != 1164 or built["steps"][695]["row_count"] != 1172:
        raise SystemExit("row counts")
    if len(built["rows"][691]) != 1164 or len(built["rows"][695]) != 1172:
        raise SystemExit("canonical rows")
    root691 = built["a"][691]["header"]["utxoCommitment"]
    root695 = built["a"][695]["header"]["utxoCommitment"]
    if root691 != ROOT_691 or root695 != ROOT_695:
        raise SystemExit("roots")
    if built["steps"][691]["root"].hex() != ROOT_691 or built["steps"][695]["root"].hex() != ROOT_695:
        raise SystemExit("reconstructed roots")
    counts = shard_counts(adds, removes)
    if sum(item["adds"] for item in counts.values()) != len(adds):
        raise SystemExit("add shard total")
    if sum(item["removes"] for item in counts.values()) != len(removes):
        raise SystemExit("remove shard total")
    report = {
        "native_blood_executed": False,
        "parity_score": 26,
        "append_ops": op_hex(append["ops"]),
        "full_reorg_ops": len(full["ops"]),
        "refusal": {
            "walk": "692-to-695",
            "reason": REFUSAL,
            "disk_plan": False,
        },
        "shard_counts": counts,
        "extension_sha256": extension_sha,
        "forward_diff_sha256": forward,
    }
    return report, ext


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=PORT)
    parser.add_argument("--reference", type=Path, required=True)
    args = parser.parse_args()
    report, ext = prove(args.repo, args.reference)
    digest = hashlib.sha256(ext).hexdigest()
    if len(ext) != 6144 or digest != EXTENSION:
        raise SystemExit(f"extension {len(ext)} {digest}")
    (HERE / "extension.bin").write_bytes(ext)
    text = json.dumps(report, indent=2) + "\n"
    (HERE / "VERIFICATION.json").write_bytes(text.encode())
    print(
        "691->695 append ops 3 before 234 after 235; "
        "refused 692->695 ops 7 (deletes settled row 692 and rewrites row 691); "
        f"extension {digest}"
    )


if __name__ == "__main__":
    main()
