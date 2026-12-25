# Original archive ordinary replay, extended (Blood-native offline)

This package builds on the existing first ordinary transaction boundary. It
connects three independently tested sibling modules rather than reimplementing
their cryptography, transaction rules, or DAG window algorithms:

- `genesis-coinbase-archive-extended` supplies the verified original 212-row
  prefix, complete state at 212, verified coinbase-only sequence and state
  receipts at each earlier row.
- `archive-context-windows` rederives the authenticated archived header/body,
  GHOSTDAG/parent/DAA/moving median time/work, proof level, original merge order,
  and inactivity shortcut context from the complete prefix.
- `historical-transaction-replay-extended` binds each actual branch's complete
  accepted-past state and verifies the ordered accepted source batches, exact
  signature hashes and signatures, masses, fees, and child own transaction
  against the actual historical UTXO state.

The callable `kaspa.archive_ordinary_extended.replay(seed, source)` admits only
213–221 complete ordered original public Custom450 source rows (plus the
verified Devnet genesis seed). It checks both prefix derivations agree, rebuilds
the row 211 state by walking its verified coinbase-only selected chain, seals it
against the original header MuHash, and binds both original row 211 and 212.
Then it advances each row's **actual selected-parent branch** (not the previous
enumeration row) without caller-supplied transaction verdicts, roots, or fees.
Every accepted transaction identity must exactly match the original body
candidate and ordinal; declines are excluded from global accepted activity
indexes. The full source receipt must cover every candidate. The child's own
ordinary transaction is verified, not applied to its own accepted-past root.

## KIP-21 sequence, exact original rewards

A private reusable one/two-active-lane transition implements per-lane activity
Merkle digests, selected-parent lane-tip lookup, active-leaf last-blue scores,
expiry at the current score minus F=200, reactivation from the selected
parent's commitment, retaining untouched live lanes, compressed
two-leaf sparse Merkle root (reuse previous verified primitive), ordered miner
payload leaves from *all* merged sources, context, shortcut, state root and
next sequence commitment. The native lane starts independently on the
row-214 and row-215 branches. Row 213 remains coinbase-only. Row 221 merges five
ordinary source blocks and verifies the correct source-by-source reward
amounts and payout scripts, as well as both declared commitments.

Explicit archived Custom450 override: 1 BPS, K=20, sampled DAA window 32/min16,
PMT sample10/window27, maturity200, storage parameter10000, finality200,
pruning450, Crescendo and normalized Toccata active at genesis. The source
archive explicitly sets `skip_proof_of_work=true`; its original fixed header
proofs were evaluated by the prior verified modules, and did **not** pass the
target. This package is not live network admission, a node, a mining tool, or
wallet. It does not produce or sign any transactions. It supports the exact
bounded source roster, v0 ordinary standard P2PK context, v1 coinbase, native
and coinbase lanes, no reds or non-DAA merge sources, no pruned states,
no covenant or arbitrary-script execution, no arbitrary SMT store or
persisted consensus state, and no claims about activation across current
networks. All other cases fail closed. Four explicit synthetic timing tests
exercise untouched/expired/retouched lanes; they are not actual archive rows.

## Reproducibility

Pinned upstream Rusty Kaspa v2.3.0 source, original archive
`testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz`,
SHA-256
`b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970`.
See pinned upstream `consensus/src/pipeline/virtual_processor/utxo_validation.rs`
(`collect_mergeset_seq_data`, `resolve_lane_updates`, `build_seq_commit`),
`consensus/seq-commit/src/hashing.rs`, and `crypto/smt/src`.

`generate.py --check` independently recomputes exact KIP-21 receipts from the
original gzip archive, prior independent context/transaction oracle receipts,
and reference cryptographic calculations (not Blood output).
`fixture-manifest.json` includes all nine original child roots/rewards,
intermediate per-lane tips, source order, and diagnostic timing vectors.
`test.sh` stages byte-checked unchanged sibling packages into separate temporary
workspace, with only required temporary-manifest package-name normalization.
Blood 0.0.22 + Clang 19.1.7, offline check, VM unit tests, native dev and release.
Use a filesystem-backed TMPDIR because generated native artifacts can be
large. The complete native actual replay is deliberately not claimed to
fit Blood's default VM cumulative byte-work cap.
