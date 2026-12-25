# Archive wire → scaled pruning-proof geometry + UTXO witness

This is an offline Blood-native composition of three previously verified modules:
the original Custom450 historical point602 reconstructed proof wire, the scalable
per-level weighted GHOSTDAG/MLS comparison and reachability projection, and the
actual accepted-past point602 UTXO witness. It does not operate a network or
mutate a database. The source archive explicitly skips PoW: all 602 non-genesis
headers in the point's retained history independently failed their declared
fixed-target check. No current Testnet-10 proof validity or adoption is inferred.

## Exact supported historical scope

* Historical reference: original row1052 references point602
  `7ddaaf364afb5815425ecf163fd60d25bc6f78570e386b66110c725607d5808c`.
* Exact 1200-source historical review, independently reconstructed Rust protobuf
  wire: 255 levels, 603 unique headers, 998 references, 265 chunks + Done.
  This is not captured peer traffic or the source Rust minimum proof builder.
* Exact independently pinned 3056-row original canonical source is reopened.
  The scaled projection remaps the wire witness identities and preimages,
  recalculates level-local weighted GHOSTDAG score/work, selected parents,
  proof tips, and cross-level M anchors.
* Rust-derived apply-layout projection: 603 retained, 67 selected-chain
  overrides, 68 chain rows, selected context599, cutoff/shortcut401. All
  retained ancestry matches. This is a derived layout, not an applied proof.
* Conditional historical comparison: original defender point402/relay855 and
  challenger point602/relay1052, common row402 on level0; defender total
  147,776,578; challenger total 195,287,512. The arithmetic is superior, but
  the existing comparison does not grant authenticated current defender or
  relay-history authority.
* The actual root-backed 987 original typed UTXO rows at point602 match its
  header's MuHash and typed-state pin. The original point602 accepted sequence
  commitment is bound to the same sealed header. The shortcut row401 sequence
  is independently computed from actual header geometry, but no actual
  shortcut SMT wire was provided or validated here. A matching point snapshot
  does not authenticate a trusted block/body window or permit import.
* The fixed current 251-level wire observer rejects the historical level254
  message; archive geometry's current-adoption API refuses the wrong scope.

`kaspa.archive_wire_scaled_proof.bind(Source,HistoricalReview,SnapshotReview)`
accepts only already sealed reviewed source types and checks independent
point/wire/snapshot pins, complete numeric geometry and layout, and the exact
historical comparison. `report` gives a diagnostic copy. `Review` is sealed;
`request_network_adoption` always refuses. Two cross-package privacy probes
verify that a caller cannot forge either the review or adoption token.

`generate.py` independently reconstructs the exact 255 per-level source table
using Python sets and integer arithmetic, compares the prior wire roster digest,
computes local weighted coloring and the reachability/application layout,
and emits the exact expected digest and comparison vectors. It does not call
Blood or generate proof-of-work. See `source-receipt.json` for original source
and constituent code fingerprints.

Reproduce from a complete checkout (with pinned Blood 0.0.22 and verified native
Clang/LLD toolchain for the native case):

```sh
python generate.py --check
python run_tests.py /path/to/blood check
python run_tests.py /path/to/blood vm
python run_tests.py /path/to/blood native
python run_tests.py /path/to/blood privacy
```

Use a workspace TMPDIR with sufficient free space. Source-only staging reuses the
existing validated previous math/observer/authority sources. Identical duplicate
namespaces are deduplicated by byte comparison. The explicit archived clone of
the frozen observer differs in historical level count/namespace. It never
modifies the current observer or any earlier package. Exact source checkpoint
materializers verify bytes before staged native testing. The VM runs one small
negative/profile control; the genuine archive-scaled composition is native.
No full5000 engine replay is duplicated. No funds, signatures, mining, network,
or production storage operations were attempted.
