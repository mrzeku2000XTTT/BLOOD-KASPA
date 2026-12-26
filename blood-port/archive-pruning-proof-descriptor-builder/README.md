# Original archive retained pruning-proof descriptor constructor

Blood-native, source-derived port of the pinned Rusty Kaspa
`consensus/src/processes/pruning_proof/build.rs` descriptor construction and
reconstruction mechanics, using the actual sealed 3056-row original Custom450
archive header context. The scope is **complete known retained archival DAG**:
not a current Testnet-10 proof, not a captured historical wire proof, and not
an observation of the original pruned database's actual stored descriptor.
The full original source explicitly used skip-PoW. No current admission or
proof import is offered.

## Implemented decision path

* Select the pruning point or the appropriate reachable higher-level parent
  by exact header blue work/hash ordering. A previous sealed descriptor's
  tip must be in the selected tip's global past.
* Reverse-topological candidate traversal, constrained to the previous
  descriptor root's global future. Strict parent-work ordering makes sorting
  the complete bounded reachable roster observationally equivalent to the
  Rust max-heap traversal.
* Pinned dominant-child future count: account for its known future, then
  traverse other children while excluding its global future. Hash-set ties
  are unspecified by Rust; this port accepts a tie only if **every** equally
  dominant child produces the same count. All actual 13 advances satisfy
  this condition. An incompatible synthetic tie refuses.
* Candidate root must contain the next higher proof level's depth-`M`
  anchor in its global future. Check at least 2M future mass and header
  base-level depth floor (33 for actual M16); compute actual retained
  level-local weighted GHOSTDAG in `future(root) ∩ past(tip)`. Accept root
  genesis or realized depth ≥32, with required block present.
* Increase future threshold by floor(1.1×) after an insufficient candidate;
  test a previous-root fallback and retain Rust's eight highest
  `(future_size,hash)` candidates for its final migration fallback order.
  The latter path is not encountered in the complete known retained
  archival fixtures, and no physically pruned/migrated store parity is claimed.
* Process all 255 levels high-to-low, apply exact level work floor,
  selected parent, and depth-M chain rule. Produce immutable descriptor
  root, tip, count, required anchor and level-local weighted coloring.
* Independent reconstruction from the source header graph, following
  `proof_from_descriptor`'s backward and bottom-up traversals over the
  retained diamond. All actual reconstructed rosters exactly equal the
  selected descriptor rows and expected counts.

The original source pin is the earlier independently validated scaled proof
source (3056 canonical headers and actual measured level metadata):
`27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2`.
Only the exact original archive scope is accepted. Every candidate relay
must be an actual source header referring to the pruning point and be on
its derived selected-parent descent. Previous descriptors are same source,
strictly earlier, and ancestry-bound. New/current profiles are refused.

## Actual native results

All 13 original first-reference pruning advances through source row3055
replayed sequentially using the previous sealed descriptor. Independent
Python sets/integer oracle and Blood bitsets/GHOSTDAG match the complete
descriptor audit digest for every advance. Each digest covers ordered rows,
root, tip, count, depth-M anchor, level-local coloring digest, work, score,
attempt count and dominant tie count on all 255 levels. **6,856 total
level-reference occurrences across the 13 proof descriptors.**

| Point | First reference | Compact references | Unique headers | Level0 root |
|---:|---:|---:|---:|---:|
|206|657|471|175|34|
|402|855|478|169|256|
|602|1052|513|192|439|
|802|1252|515|190|648|
|1003|1452|481|154|898|
|1202|1652|563|226|1032|
|1403|1855|500|160|1297|
|1601|2054|556|220|1450|
|1802|2255|572|235|1646|
|2002|2455|556|211|1851|
|2200|2653|554|209|2057|
|2401|2852|549|202|2274|
|2604|3055|548|197|2480|

For point602, the previous complete genesis-rooted projection was 998
references/603 unique. The descriptor search retains 513 references/192
unique. Level0 root439 to tip602 contains 160 headers and has 159 local
blue score. This demonstrates actual compact selection on the original
known retained graph; it does not prove the Rust live DB emitted those exact
headers. The terminal descriptor audit digest is
`c1746c3468644401017cbe6014af6bc780361585282144c8570ebecad7d600cc`.
All actual levels succeeded in one root attempt; synthetic internal
test-only graphs separately exercise insufficient-depth threshold
retries and previous-root fallback.

## API and reproduction

This overlay stages with the previous frozen
`kaspa_scalable_pruning_proof_context` package (no changes to prior source).
`build_archive_descriptor(Source,point,relay,Option<ArchiveDescriptor>)`
returns an opaque sealed descriptor; `descriptor_levels` and
`descriptor_report` copy diagnostics; `reconstruct_archive_proof` independently
rebuilds exact ordered **source row rosters**, not transport bytes.
`descriptor_adoption` always refuses. Source, descriptor and internal
computation helpers cannot be forged from an unrelated consumer; three
compiler privacy probes refuse forged construction, mutation and private
helper access.

Run from this directory with pinned Blood0.0.22, verified Clang/LLD
for native and a writable workspace TMPDIR:

```sh
python generate.py --check
bash run_tests.sh check
bash run_tests.sh vm
bash run_tests.sh native
bash run_tests.sh privacy
```

The independent Python oracle consumes the original compressed archive and
the earlier pinned canonical proof source with measured level metadata. It
does not invoke Blood or search proof-of-work. The JSON receipt compactly
describes repeated high singleton levels (all genesis) while the complete
audit digest covers every level and ordered source row. Native uses existing
checkpoint materializer and exact source SHA pins. VM3/3 synthetic mechanics,
native4/4 (including all13 real advances and independent roster
reconstruction), 3/3 external privacy refusals, check/lint0. No full5000
body/state replay is duplicated. No network, mining, funds, physical pruning
or current proof adoption was performed. Full actual current authenticated
history, pruned-store reachability metadata, complete live proof validation
and original peer wire proof are still outside this supported scope.
