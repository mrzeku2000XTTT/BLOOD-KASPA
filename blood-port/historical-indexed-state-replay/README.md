# Indexed large-state historical transaction replay

`kaspa_historical_indexed_state_replay`, namespace
`kaspa.historical_indexed`, adds a deterministic bounded indexed UTXO view to
the earlier fixture-bound historical transaction adapter. It is a new
source-only package, leaving earlier validation and replay modules unchanged.
Public original Go-reference witness signatures and UTXO data come from pinned
Rusty Kaspa v2.3.0 normalized Custom450 archive. No private fixture, new
signatures/keys, wallet operations, live funds, network broadcasts, or
production consensus claims.

## Indexed state

Blood 0.0.22's shipped `std.BTreeMap<Vec<u8>,Record>` provides the ordered
balanced-tree implementation. An exact canonical key consists of all 32
transaction ID bytes and the full little-endian u32 output index. No truncated
key, hash collision, insertion history, or runtime hash seed is used. Public
`UtxoIndex` is opaque and supports:
- `index_from_rows`: bounded complete-state construction, unique exact keys,
  valid encoded row lengths/amounts and archive noncovenant profile.
- `index_lookup`: one tree lookup, no linear scan of other UTXOs.
- `index_count`, `index_payload`, `index_rows`: exact cardinality, bytes, and
  deterministic ordered materialization when exporting.
- `index_apply`: independent clone with exact preflight of removal records,
  duplicate removals/additions, unremoved-output collisions, count and byte
  budget. Applies only after all preflight checks, preserves original state.

Input/output lookups and diff preflight/insertion/removal now use the tree
instead of repeatedly scanning the full state. The sealed historical adapter
makes one working index clone per child from the selected authenticated
predecessor, executes every transaction in each source against one immutable
view, then updates that private index in-place using its validated source
diff. MuHash advances in parallel through the same exact diffs. Cloning when
holding sibling branches or exporting proof handles remains explicit.
Complete bind constructs the index and computes full canonical MuHash once;
checkpoint row export and endpoint independent root rebuild still walk all
records. Thus lookups and per-row mutations use B-tree search, not repeated
O(state size) scans; whole-state copies and root reconstruction are still
linear/full-state tasks. No RocksDB, disk persistence, or arbitrarily large
performance claim.

Hard limits: 8,192 UTXO records, 8 MiB canonical encoded row payload, 256
removals and 256 additions per diff. Bounded native capacity test includes
all 8,192 indexed keys, all-key lookup, 256-row remove/add and reverse,
duplicate/malformed/collision/mismatch refusal and original-state preservation.
Historical actual maximum proven below is 6,820 records.

## Genuine public later boundaries

The complete archived predecessor graph, original header/body hashes,
coinbase source outputs, eligibility, amounts/storage mass, UTXO maps and
all 5,001 actual state commitments were independently reconstructed again.
The prior complete public audit SHA
`f1a9d9d75e8fb8c1750b4459a538a203dbdd356b5e641a8451f5d0f665f28f55`
already independently verified all 4,789 original Schnorr signatures and
14,582 branch-context source accepts in this corpus, zero declines. This
new predecessor reconstruction rechecks every root and mass but re-executes
the genuine independent Schnorr oracle at target boundaries, rather than
claiming a second full all-signature audit. Native actual bounded replay
checks every witness in the five precise child source rosters.

There are 111 original nonzero storage transactions; none are multi-input.
The first genuine **one-output** positive commits storage mass 1667 at source
687, accepted at original child 691. Actual maximum storage mass 4722
occurs at source rows 1983 and 1987, accepted at original children 1989
and 1990 respectively. Native proofs compose the exact original source
bodies and authenticated selected state, never a generated or reused false
signature.

| Original child row | Selected and ordered sources | Accepted ordinary | Fee (sompi) | Storage / compute / transient | UTXO count |
|---|---|---:|---:|---|---:|
| 691 | 688, 690, 687, 689 | 4 | 5 | 1690 / 7732 / 4848 | 1164 |
| 1989 | 1984, 1983 | 2 | 3 | 9305 / 4072 / 2528 | 3754 |
| 1990 | 1989, 1987, 1985, 1988, 1986 | 5 | 8 | 7222 / 9356 / 5904 | 3759 |
| 4996 | 4994, 4991, 4992, 4993 | 4 | 4 | 0 / 6496 / 4224 | 6816 |
| 5000 | 4996, 4995 | 2 | 2 | 0 / 3248 / 2112 | 6820 |

Exact committed roots:
- Row 691: `e43a9b9d0da32c5c445b8b22ff56647b021c179ce2f1b6dff974a3b4fa45a022`
- Row 1989: `11830d81731d49145cb49b14f57907e95e672850c2a69bb527ed06b4336f1a89`
- Row 1990: `27d4286338c3e775b663963e4274af82e2c11dd75901b2b8c9090c3a731c967a`
- Row 4996: `fcfeb969ba93937e274927a1a82a2b2e6b745c16e1f34bd2b9cee8e4c8803f48`
- Final row 5000: `d7df22329382de0efe38fe859c6837d8d1bcf34cfabad4fce9ebffc18bd77d36`.

Per-source identities, full original hashes, signatures/digests, spent
outpoints and source accepting DAA, fees, masses, original own witness,
coinbase diff and actual child roots are checked. Each native window
starts from original complete root-checked UTXO seed rows (688, 1984,
4994), advances through its actual child roster(s) above, and rebuilds the
final child complete state root anew. The final 6,820 state is the exact
prior independent full-corpus result, not an artificial capacity-only test.

API: `bind_source(Corpus,ArchiveBlock,complete_rows)`, `accept_child`,
`verify_own_input/verify_own_all`, `child_bound`,
`rows/count/root/daa/at/block_id`, `source_receipt/source_count`,
`accepted_count/declined_count/fees/masses/own_spends/coinbase_diff`.
Identity and child roster are fixture-bound to the exact known original
archive sources. Unimplemented scripts/arithmetic and missing context
fail closed; not fabricated consensus declines. All actual ordinary
transactions remain v0 native standard Schnorr P2PK single-input, zero
locktime, no covenant, real SIGHASH_ALL. No signed multi-input positive,
genuine historical rejection or double spend exists in these archived
corpora. This is **not** generic DAG/PoW/header-window admission,
sequence-root, reward or chain synchronization qualification through 5000;
those remain separately verified components. It is actual authenticated
UTXO transaction replay against the archive's own pinned commitments using
the test config (1 BPS, K20, maturity 200, mass param10000,
Crescendo activation0, fixture skips PoW).

## Reproduction and source checkpoints

Run `./test.sh --native` with pinned Blood 0.0.22 and clang-19, disk-backed
TMPDIR. Stages only source dependencies, materializes exact original paths,
runs independent oracle `--check`, check/lint, VM core diagnostics,
then native complete rooted proof/capacity tests. See `verification.log`.

The original-source receipt is 11,996,507 bytes SHA256
`67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53`.
Native fixture test source is 2,341,877 bytes SHA256
`483d1da6f584ed846c54fce5e752ded879065b8c1136c743ae707e57349428c5`.
Publish only `checkpoints/` manifest and its four ASCII gzip/base64 data
chunks (<512 KiB each) plus `materialize.py`, not the two duplicate
materialized originals. Every original byte is checked on restore;
`python3 materialize.py` only writes absent allowlisted original paths,
preserves matching data, and never overwrites different files or symlinks.
Fresh materialization, matching replay, deterministic repack and refusal
checks are in `checkpoint-verification.log`. All other source dependencies
are available at their earlier package paths.

Public original archive SHA256
`b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970`.
Pinned upstream:
<https://github.com/kaspanet/rusty-kaspa/tree/v2.3.0/testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth>,
<https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/core/src/mass/mod.rs>,
<https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/src/pipeline/virtual_processor/utxo_validation.rs>.

Final toolchain verification: **check passed, 0 lint findings, VM 8/8,
native 12/12**, no failed, refused or skipped tests. Exact five native
actual child transitions included 17 original accepted ordinary source
evaluations, plus all original own child witnesses, complete branch-state
roots and the 8,192-key capacity/diff test. Entire local runner (independent
full predecessor oracle, staging, check/lint, VM and native compilation and
tests) took 52.678 s wall time on this test host. This is a reproducibility
timing, not a direct isolated lookup benchmark or a claim of node throughput.
