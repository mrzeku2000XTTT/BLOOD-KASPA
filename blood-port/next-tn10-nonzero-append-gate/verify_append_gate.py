#!/usr/bin/env python3
"""Post-26 archive gate for the original Custom450 691 to 695 append.

The durable store at 26/100 already selected sibling 691 over 692. Both
siblings share one UTXO root. The next original block, row 695, changes
that set. This script rebuilds that transition from the pinned public
archive and admits only the append that matches it.

It does not run the Blood compiler, write a data directory, contact a
peer, or raise the parity score. Rusty Kaspa remains a file reference.
The original fixture skips proof of work.
"""
import argparse, hashlib, importlib.util, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PORT = HERE.parent
PRIOR = PORT / "next-tn10-nonzero-selected-reorg" / "reference.py"
ARCHIVE = "b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970"
RECEIPT = "69bce923940ac404c733e49be5c0e1176a89f4e5d6bfe1c938e7f43a47ff1820"
EXTENSION = "f3208999e0297d7aa1e32eea35634dfa60b2f5c60ad3faa389afcb2a90591d95"
FORWARD = "59b40b09484b7c388a149a2d36634281182949e022dedc14de458baedb1c7e9f"
ROOT_691 = "e43a9b9d0da32c5c445b8b22ff56647b021c179ce2f1b6dff974a3b4fa45a022"
ROOT_695 = "bc200127f74e8ffbda9d3567a8bdf380bdc04e5614cfed2d13512117be585812"
TIP_692 = "af2784b2fa5f17b3ec80a5e8950c180b637146727f9057d65adf7993737bbb15"
TIP_691 = "b221a50c0b328911a37f0b776dcae610db3bf3340922164b74c0e3e390d617a5"
TIP_695 = "c490e1883e118a260ba4f9a761f6c237156d574199373125315837010d489eb8"
MARKER_692 = "7005a6b5b097789f6ed1d6f68ca52e3cc9cf8b95c2e8af4925eabbdc4408ae48"
MARKER_691 = "480095a2a705331e1734ded0984acb14e77f8d84fe3cc75503804681bc204e87"


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def shard(row):
    # Same split as archive-indexed-persistent-state: key is prefix 27
    # plus the tx id, and the shard is the first tx-id byte shifted by 2.
    return bytes.fromhex(row["id"])[0] >> 2


def shards_of(adds, removes):
    return tuple(sorted({shard(row) for row in adds + removes}))


def gate(proposal, expect):
    if proposal["current_authorized"]:
        return "authority"
    if proposal["notification_dispatch"] or proposal["lane_tree_written"]:
        return "dispatch"
    if proposal["sequence_authenticated"] or proposal["header_fully_validated"]:
        return "overclaim"
    if proposal["previous_marker"] != MARKER_691:
        return "generation"
    if proposal["old_tip"] != TIP_691 or proposal["new_tip"] != TIP_695:
        return "tip"
    if proposal["old_root"] != ROOT_691 or proposal["new_root"] != ROOT_695:
        return "root"
    if (proposal["old_rows"], proposal["new_rows"]) != (1164, 1172):
        return "rows"
    if (proposal["removes"], proposal["adds"]) != (4, 12):
        return "diff"
    if (proposal["old_highest"], proposal["new_highest"]) != (233, 234):
        return "index"
    if proposal["index_ops"] != 3:
        return "index-ops"
    if proposal["changed_shards"] != expect or proposal["reused_shards"] != 64 - len(expect):
        return "shards"
    if not expect or len(expect) == 64:
        return "shards"
    return None


def proposal_from(expect):
    return dict(
        previous_marker=MARKER_691, old_tip=TIP_691, new_tip=TIP_695,
        old_root=ROOT_691, new_root=ROOT_695, old_rows=1164, new_rows=1172,
        removes=4, adds=12, old_highest=233, new_highest=234, index_ops=3,
        changed_shards=expect, reused_shards=64 - len(expect),
        current_authorized=False, notification_dispatch=False, lane_tree_written=False,
        sequence_authenticated=False, header_fully_validated=False,
    )


def cases(expect):
    base = proposal_from(expect)
    wrong_shards = tuple(sorted((set(expect) ^ {0})))
    mutations = {
        "exact-691-to-695-append": {},
        "refuse-current-authority": {"current_authorized": True},
        "refuse-notification-dispatch": {"notification_dispatch": True},
        "refuse-lane-tree-write": {"lane_tree_written": True},
        "refuse-sequence-authenticated": {"sequence_authenticated": True},
        "refuse-full-header-claim": {"header_fully_validated": True},
        "refuse-pre-26-marker": {"previous_marker": MARKER_692},
        "refuse-old-sibling-tip": {"old_tip": TIP_692, "index_ops": 7},
        "refuse-equal-root": {"new_root": ROOT_691, "new_rows": 1164, "removes": 0, "adds": 0, "new_highest": 233, "index_ops": 2, "changed_shards": (), "reused_shards": 64},
        "refuse-row-count": {"new_rows": 1164},
        "refuse-short-diff": {"adds": 11},
        "refuse-unchanged-shards": {"changed_shards": (), "reused_shards": 64},
        "refuse-wrong-shard-set": {"changed_shards": wrong_shards, "reused_shards": 64 - len(wrong_shards)},
        "refuse-seven-op-reorg-on-691-store": {"index_ops": 7},
    }
    out = []
    for name, change in mutations.items():
        item = dict(base)
        item.update(change)
        reason = gate(item, expect)
        want = None if name.startswith("exact-") else "refused"
        got = "admitted" if reason is None else reason
        if (reason is None) != name.startswith("exact-"):
            raise SystemExit(f"{name}: got {got}, want {want}")
        out.append({"name": name, "result": got})
    return out


def prove(repo, reference):
    prior = load(PRIOR, "nonzero_reference")
    archive = reference / "testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz"
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    if digest != ARCHIVE:
        raise SystemExit(f"archive digest {digest}")
    built = prior.source(repo, reference)
    admission, records, payout, _own = prior.evidence(built)
    ids = built["ids"]
    full = prior.selected(ids, built["parents"], 692, 695)
    append = prior.selected(ids, built["parents"], 691, 695)
    note = prior.s.notify_pin([ids[691], ids[695]], [ids[692]], records, True)
    diffs = built["diffs"]
    forward = prior.p.diff_pin(diffs[2])
    if forward != prior.p.diff_pin(diffs[3]):
        raise SystemExit("692 and 691 do not share the 695 forward diff")
    adds, removes = diffs[2]
    if (len(removes), len(adds)) != (4, 12):
        raise SystemExit(f"diff counts {len(removes)} {len(adds)}")
    if built["steps"][691]["row_count"] != 1164 or built["steps"][695]["row_count"] != 1172:
        raise SystemExit("row counts")
    if len(append["removed"]) != 0 or [x.hex() for x in append["added"]] != [TIP_695]:
        raise SystemExit("691 to 695 is not a single append")
    if [x.hex() for x in full["removed"]] != [TIP_692] or [x.hex() for x in full["added"]] != [TIP_691, TIP_695]:
        raise SystemExit("692 to 695 path")
    if len(full["ops"]) != 7 or len(append["ops"]) != 3:
        raise SystemExit(f"ops {len(full['ops'])} {len(append['ops'])}")
    if len(append["before"]) != 234 or len(append["after"]) != 235:
        raise SystemExit("selected index length")
    receipt = b"KBNZRE27" + b"".join(prior.blob(z) for z in (
        prior.hx(prior.OLD_REORG), prior.sha(built["ext"]),
        *[ids[k] for k in (688, 692, 691, 695)],
        *[prior.hx(built["a"][k]["header"]["utxoCommitment"]) for k in (688, 692, 691, 695)],
        *[prior.row_pin(built["rows"][k]) for k in (688, 692, 691, 695)],
        *[prior.p.diff_pin(v) for v in diffs],
        prior.r.index_pin(full["before"]), prior.r.index_pin(full["after"]), full["pin"],
        admission, note, prior.hx(built["a"][695]["header"]["acceptedIdMerkleRoot"]),
    ))
    receipt += prior.hashes(full["removed"]) + prior.hashes(full["added"]) + prior.le(len(full["ops"]))
    receipt += b"".join(bytes([k]) + prior.le(idx) + prior.blob(h) for k, idx, h in full["ops"])
    receipt += b"".join(prior.le(k) for k in (233, 234, 1164, 1172, 4, 12, 5, 6, 1))
    receipt_pin = prior.sha(receipt).hex()
    if receipt_pin != RECEIPT or prior.sha(built["ext"]).hex() != EXTENSION or forward.hex() != FORWARD:
        raise SystemExit(f"pin mismatch {receipt_pin}")
    if built["a"][691]["header"]["utxoCommitment"] != ROOT_691 or built["a"][695]["header"]["utxoCommitment"] != ROOT_695:
        raise SystemExit("roots")
    if ids[692].hex() != TIP_692 or ids[691].hex() != TIP_691 or ids[695].hex() != TIP_695:
        raise SystemExit("tips")
    touched = shards_of(adds, removes)
    checked = cases(touched)
    return {
        "scope": "Custom450 skip-PoW archive append from the post-26 selected tip 691 to original row 695",
        "native_blood_executed": False,
        "parity_score": 26,
        "rustc_recompiled": False,
        "archive_sha256": digest,
        "extension_sha256": EXTENSION,
        "combined_receipt_sha256": receipt_pin,
        "forward_diff_sha256": forward.hex(),
        "admission_sha256": admission.hex(),
        "rows": {"691": 1164, "695": 1172},
        "diff": {"remove": 4, "add": 12},
        "selected_index": {"before": 234, "after": 235, "append_ops": 3, "full_reorg_ops": 7},
        "changed_shards": list(touched),
        "reused_shards": 64 - len(touched),
        "payouts": payout,
        "declared_sequence_sha256": built["a"][695]["header"]["acceptedIdMerkleRoot"],
        "sequence_authenticated": False,
        "header_fully_validated": False,
        "current_authorized": False,
        "cases": checked,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=PORT)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=HERE / "VERIFICATION.json")
    args = parser.parse_args()
    report = prove(args.repo, args.reference)
    text = json.dumps(report, indent=2) + "\n"
    args.output.write_bytes(text.encode())
    print(f"admitted 691->695 across {len(report['changed_shards'])} changed shards and {64 - len(report['changed_shards'])} reused; {len(report['cases'])} gate cases; receipt {report['combined_receipt_sha256']}")


if __name__ == "__main__":
    main()
