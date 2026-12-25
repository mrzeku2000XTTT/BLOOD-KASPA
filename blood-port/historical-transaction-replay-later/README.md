# Historical transaction replay: later public archive windows

This independent Blood 0.0.22 package extends the previous native
`kaspa_historical_transaction_replay_extended` adapter without modifying it.
It is **offline and fixture-bound**, not a node admission API. All witnesses are
existing public upstream Kaspa integration-test data. Nothing was newly signed,
no private wallet data was used, and no network transaction occurred.

## What the whole archive actually contains

The exact original compressed files were scanned through EOF, not merely the
earlier 221-row prefix. All three are vendored in the pinned Rusty Kaspa v2.3.0
repository under `testing/integration/testdata/dags_for_json_tests/`.

| Archive | Original block rows | Ordinary original source transactions | Multi-input originals | Repeated consumed outpoints |
| --- | ---: | ---: | ---: | ---: |
| `goref_custom_pruning_depth/blocks.json.gz` | 5,001 | 4,789 | 0 | 0 |
| `goref-1060-tx-265-blocks/blocks.json.gz` | 266 | 223 | 0 | 0 |
| `goref-notx-5000-blocks/blocks.json.gz` | 5,001 | 0 | 0 | 0 |

No genuine signed multi-input transaction or repeated-spend case exists in these
archives. The earlier synthetic reuse of one signature on a manufactured second
input remains a **negative** test, not a genuine positive.

Additionally `python3 generate_vectors.py --audit-complete` independently
reconstructed the complete ordered source rosters, all original header and
body hashes, selected-past UTXO maps, exact original signature inputs and
MuHash state commitments for **both actual spending corpora**. It checked 5,001
Custom rows and 266 Goref rows; 4,789 + 223 original own Schnorr signatures;
14,582 + 740 accepted source evaluations, and **zero declined source
evaluations**. Repeated evaluations of the same genuine source in branch
contexts are not distinct transactions. The no-transaction corpus had no
spending context to audit and is structurally scanned only here. No positive
rejection or multi-input claim is manufactured.

Custom maximum observed state: 6,820 UTXO rows; final row 5000 root
`d7df22329382de0efe38fe859c6837d8d1bcf34cfabad4fce9ebffc18bd77d36`.
Goref final row 265: 476 UTXOs, root
`f095f4839906b108bb74e0128f2f9d0d0ebe8da526787774877d5a78bbfebcc8`.
This full-corpus audit is **independent Python**, not full native Blood
qualification at 5,001 rows. The actual native bounded proof is below.

The first independently verified nonzero storage commitment occurs at Custom
source row 641 (2 mass units). At child row 645, the actual source order
[644,641,643,642] contains four original ordinary source transactions each
committing 2 storage units. See the separate
`historical-large-state-replay` package for the >1,024-state proof, not this
package's scope.

## Native exact later windows

The adapter authenticates exact pinned header canonical preimages and body
Merkle roots, validates body isolation, verifies every original v0 standard
Schnorr P2PK signature against the complete rooted predecessor state, checks
coinbase maturity and relative sequence gates, computes exact fee/storage/
compute/transient mass, and composes source batches in their documented
order. It checks actual child UTXO commitment and verifies child's own
unapplied ordinary witnesses at source DAA. Each native test window begins
from complete root-checked original state preimages; every endpoint also
rebuilds MuHash from the complete row set and checks materialized state
equivalence. Seeds covering an exact source roster across sibling branches
are not fabricated histories.

| Native actual later range | Rows | Accepted source evaluations | Declines | Own signatures | Final UTXOs |
| --- | ---: | ---: | ---: | ---: | ---: |
| Custom450 222–320 | 99 | 278 | 0 | 99 | 422 |
| Goref1060 221–265 | 45 | 664 | 0 | 180 | 476 |

Custom row 320 root:
`7524f943ed2312e2395236e0b86ce33a59ba7b225a71650a554f0e2f6ea693c1`.
Goref row 265 root:
`f095f4839906b108bb74e0128f2f9d0d0ebe8da526787774877d5a78bbfebcc8`.
Checks include source row/hash, ordinary transaction ID/full hash, ordinal,
fee, each actual spent outpoint/accepting DAA and signature digest, source
accept/decline counts, aggregate fees/masses, coinbase diff and child own
digest. Custom source roster/DAA agrees with separately native verified
`archive-context-windows/source-receipt.json` through row 320. Other
consensus gates (headers/work/windows/sequence/coinbase subsidy) remain
separate and are composed by the archive ordinary replay package.

## API and proof limits

`kaspa.historical_later` has the prior adapter interface:
`bind_source(Corpus,ArchiveBlock,complete_rows)`, `accept_child(Bound,merged,child)`,
`verify_own_input/verify_own_all`, `child_bound`, `state/rows/root/daa/at/block_id`,
`fees/masses/accepted_count/declined_count/source_count/source_receipt/own_spends/coinbase_diff`.
`Bound` is opaque and stores a MuHash accumulator evolved by exactly verified
diffs; no caller-supplied arbitrary root or partial witness can authorize an
accepted state. Source body batches use one immutable input view and apply only
after all candidates. Unsupported arithmetic or script shapes fail closed
rather than silently count as consensus-declined. Decline diagnostic with an
intentionally incomplete view is not a historical rejection.

This package is bounded by the underlying 1,024-row materialized state and
uses exact source roster identities in a static table. It recognizes current
Rust-normalized Go-origin Devnet test data (Crescendo activation 0, 1 BPS,
coinbase maturity 200, storage parameter 10000, mass factors 1/10/1000, skip
PoW fixture only, Custom K20/Goref K124). No claim of Mainnet/TN10 admission,
arbitrary historical activation, live consensus, authenticated generic headers,
other script types, covenants, nonzero transaction lock time, full networking,
or signed multi-input original is made. All originals are v0 native one-input
P2PK mode ALL; shared multi-input hash code exists, but no such genuine archive
positive was found. The full independent scan is reproducible but is not a
substitute for native execution.

## Reproduction

Use the verified Blood 0.0.22 compiler and clang-19 native toolchain with a
disk-backed `TMPDIR`. Run `./test.sh --native`. It stages only source
dependencies, regenerates fixture expectations with `--check`, then runs
Blood check/lint, VM core diagnostics, and the full native tests. Final
`verification.log`: zero lint findings, VM 10/10, native 18/18. The native
window helpers were split after the first compiler rejected overly nested
test functions; `native-first-resolver-limit.log` preserves that initial
load failure and counts no failed run as success. Full native fixture tests
are not reported as VM-passing.

Evidence:
- `source-receipt.json` full public prestate seeds and all later child state
  rows, source receipts, exact signatures/digests, fees and masses.
- `source-structural-scan.json` EOF source-count/duplicate check.
- `complete-corpus-audit.json` full independent root/signature evidence,
  reproducible with `python3 generate_vectors.py --audit-complete --check`.
- `complete-audit.log`, `verification.log`.

Public archive SHA256:
`b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970`,
`f372adb0ff1869fcd11f458ca1a034fe7f76c5d2ca9f0b699ae43e43307b1055`,
`6447382735fc5b4f7f1e7d54f67a3c63e76935694a3ecab32b60937a52447077`.
Pinned upstream:
<https://github.com/kaspanet/rusty-kaspa/tree/v2.3.0/testing/integration/testdata/dags_for_json_tests>,
<https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/testing/integration/src/consensus_integration_tests.rs>,
<https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/src/pipeline/virtual_processor/utxo_validation.rs>,
<https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/src/processes/transaction_validator/tx_validation_in_utxo_context.rs>.

### Compact source-only checkout

For distribution, publish `checkpoints/manifest.json` and its five data files
(four receipt chunks and one native-test chunk), together with
`materialize.py`. Do **not** duplicate the generated 22,321,689-byte
`source-receipt.json` or 2,480,633-byte `native-full-tests.blood.native` in
the published source bundle. Their original exact SHA256 values are
`4e9fe9cb463c31e93ad651c150f523a7cdb58bc8c0aab03aa3165b121b6a2bec` and
`a40bedd322823db4b6da00d6ce1907b05a42eedc9e7b0c659bb2555ecaa1ff0f`.
Run `python3 materialize.py` before reading either original file from a fresh
checkout (the test runner does so). The path and decoded bytes are identical
to the original verified source; the deterministic gzip streams have mtime 0,
ASCII base64 chunks below 512 KiB, and checked per-chunk/compressed/original
hashes. The materializer leaves matching files in place, writes only absent
allowed paths using atomic absent-only link publication, and rejects differing
files and symlinks. `--verify-only` checks without materializing; optional
`--pack` reproducibly creates checkpoints from independently verified
originals, never replacing differently hashed files. See
`checkpoint-verification.log` for an isolated materialization replay, same
byte re-pack, mismatch and symlink refusal. Downstream module users of the
receipt must materialize this package first.
