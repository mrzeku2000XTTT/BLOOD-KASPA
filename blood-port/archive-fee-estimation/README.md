# Archive-rooted fee estimation, offline review only

A Blood port of the bounded ready-frontier fee estimator in rusty-kaspa
v2.3.0, not a replacement for a synchronized node's actual fee service.
It takes only verified archived ready candidates (an opaque
`ArchivePriority` from the earlier archive priority package). It never
constructs a mining template, searches nonces, generates keys/signatures,
makes payments, contacts peers, or supplies current fees.

## Contracts

* `review_archived_fee_window(frontier, complete_order)`: the caller supplies
  a complete permutation of actual ready IDs from one authenticated Custom450
  archive root. Missing, duplicate and unknown IDs are refused. The estimator
  reconstructs **a counterfactual frontier freshly populated in that order**,
  not a recorded historical mempool or production observation. The result
  includes the original archive row/root and marks current admission false.
* `review_control_fee_window(ops,args)`: intentionally synthetic inserts and
  removes under a bounded policy. It can only return Control scope. Removing a
  key does not decay the average; reinserting does. Duplicate inserts, unknown
  removals, more than 64 simultaneously ready keys or 256 events, invalid
  amounts, zero mass, and out-of-domain arguments fail closed. The single
  leaf uses Rust weight order (cached binary64 rate cubed, absolute fee,
  raw ID), explicitly left-folded total/prefix weight; no approximation based
  on subtracting high outlier weights from a nearly cancelling total.
* `review_fee_curve`: independent bounded finite math. It reproduces the
  upstream curve, inverse, antiderivative, quantile and bucket ordering.
  The zero-weight/zero-interval and collapsed-quantile cases are preserved.
  This is not an arbitrary-f64 interface; inputs violating its explicit
  reviewed domain are refused rather than invoking Rust's assertions.
* `review_archived_fee_payload`: returns the report with archive root and the
  original protobuf **message content** for standard and experimental
  nonverbose responses. This is offline serialization, not an RPC server
  or an authorization token. No verbose next-template statistics: the pinned
  manager actually builds a template and calculates storage-mass-based
  statistics, and that would be another operation. Do not substitute normalized
  frontier mass for it. Current RPC contracts remain unchanged/unavailable.

The original equation includes a decayed transaction mass average initialized
to 2036, factor .99999; per-block capacity is reduced by each candidate outlier's
real normalized mass, and its inclusive lower prefix is recalculated. Removal
is accepted strictly when the estimated time at feerate 1.0 improves. The
estimator then computes exactly priority, two normal, and one low bucket
(1 block, 60 s, 1800 s, 3600 s with the original .25/.66/.5 quantiles).
Archive parameters are from the original Custom450 config override: 1000 ms
block time and 500,000 compute reference. For comparison, use the pinned
Rust default minimum relay fee 100,000 sompi/kg, i.e. 100 sompi/gram.
The archive candidates are genuine signature-verified permissive fixtures;
they would not pass that modern default fee floor. This is why the numerical
result must not be presented as a historical or current recommended fee.

## Evidence

Five archive windows: row688 empty, first two, all six in source-row order,
the same six in reverse order, and row691 only after the descendant's actual
parent became rooted/accepted. The six candidates were verified again from
original raw transactions and full authenticated UTXO state, using the existing
priority gate. Row688 six normalized mass = 11,847, fees = 9 sompi. All four
buckets collapse to 100 by the explicit reference floor; the example's
estimated interval differs slightly with insertion order. Row691 verifies a
separate accepted-child root and the actual signed descendant, not an invented
unconfirmed UTXO. These values are fixture diagnostics only.

Twenty oracle cases (five archive, eight synthetic frontier windows, seven
direct curves) include outlier removal of 1, 2, and 12 keys, exhausted
block-capacity branch, full 64-entry leaf, zero weight, removal and reinsertion,
high load, low floor, integer-to-f64 tie rounding, all five mathematical
inputs from the original three unit tests (including zero branches), and
additional extreme controls. The independent Python calculation matched
isolated original Rust binary64 metadata and all 160 bucket-coordinate bits
in the observed cases. Blood check/lint clean, VM 1/1 and native release 3/3
(includes previous real priority test), every metadata bit exact, direct
bucket values checked with an explicit <=8 ULP guard across math runtimes.
All five archive response payloads match exact original-schema `protoc`
bytes (standard and experimental/nonverbose), including double bits, in the
native test. Three external compiler-negative probes refuse private archive
scope issuance, sealed roster reads, and raw encoder access.

The Rust comparison is **not a full Rusty Kaspa node build**. The generator
verifies every original source SHA, copies the exact original fee module to
disposable scratch with one test-only read accessor, and extracts the exact
`Frontier::build_feerate_estimator` method text without edits. A small std
adapter supplies single-leaf ordered keys/weights and the documented
decaying-average updates, plus `Itertools` formatting/adjacent-pairs helpers
for original tests. Compiled with local rustc 1.85.1, no Cargo or external
dependencies; the three original Rust tests passed. The adapter models an
empty tree's default aggregate as zero. Full sweep-bptree, multi-leaf
rounding, full frontier lifetime, stochastic selection, global live
mempool, caching, concurrent transactions and real-time fee estimation
remain out of scope. The receipt includes exact method/source hashes.

## Reproduce

From repository root fetch only the pinned public original sources and
archive corpus with `python3 blood-port/cli-replay/fetch_public_corpus.py`.
Use local Blood 0.0.22 with its native LLVM/Clang 19 toolchain and set
`BLOOD` if it is not on PATH. Run:

```sh
bash blood-port/archive-fee-estimation/test.sh
```

The default validates committed original Rust fixtures independently with
Python and checks the exact staged file manifest. To additionally recompile
the original Rust reference and verify official protobuf encodings, use
`RERUN_RUST=1 RUSTC=/path/to/local/rustc bash .../test.sh`.
`protoc` (or `vtkprotoc-pv5.13`) must be installed. The runner and reference
compilation execute in isolated network namespaces. No upstream Rust files,
executables, external keys, or nonpublic archives are shipped in this package.
The source-only stage copies existing frozen packages, never edits them.
