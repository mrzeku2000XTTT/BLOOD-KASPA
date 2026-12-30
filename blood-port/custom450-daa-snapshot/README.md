# Custom450 archival DAA snapshot (versioned successor)

Blood 0.0.22 overlay for BK-GROK-013-R1. The canonical
`archive-full-selected-chain-map` owner stays byte-identical to main.
This package reads that owner through its public chain report, path,
hash, index, and highest APIs. It does not rewrite historical receipts
and it does not call the owner's private source helper.

## Descriptive history versus sealed snapshot

`Custom450History` and `custom450_estimate` are descriptive. A caller
can build a history or pass a raw row. That value is not a seal.
`custom450_describe_foreign` only compares a caller tip row. Its `Ok`
does not authorize anything.

`custom450_bind` is the only constructor of `Custom450Seal`. The seal
stores three bindings taken from the same owner and proof:

* snapshot: `kaspa.archive_full.source` after it matches the published
  32-byte archive pin and `chain_report.marker.source`
* point: the tip context pruning-point id, present on the selected path
* epoch: `marker.path_hash`, the immutable selected-path snapshot
  identity. It is not the live physical page revision or generation.
  It is stored only after every live `chain_hash` equals that path id
  and the proof context id.

`custom450_estimate_sealed` and `custom450_foreign_sink` accept a seal,
not a history.

## Stale live owner versus immutable snapshot

`StaleOwner` means the live map disagrees with itself: `chain_highest`
is missing, it disagrees with `marker.highest` or the path length, the
marker tip row disagrees with the path, a forward hash is missing, or
the forward hash disagrees with the path id.

`SnapshotMismatch` means the live map is internally consistent and the
proof context does not match that path: context id or row, skip-PoW
flag, genesis id, or the selected-parent link at the pruning-point
transition. A different immutable snapshot is not reported as a stale
owner.

## Scope

Custom450 skip-PoW Devnet only. The estimate target is the original
1000ms interval and is not a caller argument, so TN10's 100ms target
cannot be supplied. No current admission and no live adoption.
Samples include every validated pruning point from genesis through the
tip point, then the selected-chain step after that latest point. The
proof `advance_at` history is that point list when the point row is past
320. The first epoch, where `advance_at` refuses a point at or below row
320, is genesis plus that single point. A later tip with no validated
history is `LaterEpoch`, not a genesis-to-latest interpolation. Row 2054
keeps points 0, 206, 402, 602, 802, 1003, 1202, 1403, and 1601, so DAA
203 returns row 206 timestamp 1231006701221. The
original row 802 path used by the sealed test has 268 selected rows,
pruning point row 206 at index 67, tip index 267, step 66, sample
indexes 133/199/265/267, and transition row 658 at index 221 rather
than sibling 657. Sinks 691 and 692 are separate seals.

`joint/bind_tests.blood` is compiled inside the staged joint package
because `fixture()` is private there. `run_tests.py vm` runs the
descriptive tests. `run_tests.py native` runs the restored owner tests
and one sealed bind over the qualified chain-map staging path. Neither
command edits canonical chain-map sources.
