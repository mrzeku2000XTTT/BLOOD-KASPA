# Blood native read-only TN10 checkpoint query

Pinned Rusty Kaspa 2.3.0 `2607c4629fe3eddad4e957247c6955358fc96e04`,
Blood 0.0.22. This is the actual bounded Blood coordinator, transaction
availability gate, configured genesis/P2P protocol and durable
candidate/replay progress query interface in **one native executable**.
It is an offline diagnostic client, not a synced Kaspa node, miner, wallet,
network dispatcher, or active consensus state writer.

## Executable

`blood-tn10-query` emits JSON from actual native Blood operations.
Use explicit read-only command prefixes:

```sh
blood-tn10-query --help
blood-tn10-query --offline-fixture genesis
blood-tn10-query --offline-fixture status
blood-tn10-query --offline-fixture row 26
blood-tn10-query --offline-fixture parents 0 64
blood-tn10-query --offline-fixture missing-inputs 0 64
blood-tn10-query --offline-fixture tx 26 1
blood-tn10-query --offline-fixture tx 65 1
blood-tn10-query --offline-fixture routes
blood-tn10-query --offline-catalog /existing/private/prefix
blood-tn10-query --offline-fixture catalog-rebind /existing/exact/fixture/prefix
blood-tn10-query --offline-recovery /existing/progress-prefix /existing/candidate-prefix status
blood-tn10-query --offline-recovery /existing/progress-prefix /existing/candidate-prefix row 2
blood-tn10-query --offline-recovery /existing/progress-prefix /existing/candidate-prefix routes
blood-tn10-query --offline-recovery /existing/progress-prefix /existing/candidate-prefix parents 0 64
```

The first fixture command reconstructs the exact configured Testnet-10
genesis, verifies its zero-row MuHash and virtual sequence seed via
existing sealed bootstrap, and exercises the original **pure** native
genesis P2P server protocol in-process: actual typed RequestRelayBlocks
route1, actual response field2, independently decoded configured
canonical header, original full tx hash and original body root.
The pure protocol source is staged untouched, without its socket or
network-capable entrypoint. No listener or outbound peer connection.

The full offline fixture is the immutable original 251-header fixed
proof source and same 14 supported complete body rows from
tn10-node-evidence-coordinator. The query calls the actual prior
opaque native coordinator and exact capture adapter, not a JSON static
mock or hardcoded status. Report: 251 visible/verified fixed-declared
target headers, 14 isolated complete bodies, 43 transactions, 381 input
references, 12 observed producer signature proofs, 369 unresolved
occurrences / 321 unique missing outpoints. The 42 grouped distinct
parent/higher/ancestry/pruning references and five external direct
routes remain **evidence requests only**, never transmit authorization.
All parent/query lists are actual per-row frontier dependencies and
the header's own exact pruning hash, grouped by original hash, with
the actual affected rows. Query pages have limit1..64. Missing input
pages include every projected exact spender row/ordinal/input,
txID/full-hash, and outpoint restriction (no authenticated membership).
No result falsely counts the local configured genesis as a known
current predecessor. Current admitted block count and writable candidates
are zero; synced and networkStarted are false.

The `tx` command exposes exact source signatures, digest/amount/script,
fees and mass, original candidate's declared accepted-past root,
separate conditional selected-parent root, and the actual current
UTXO-availability gate. Rows26 and65 are real two-input original
signed transactions, fee317600 each, mass631/319 respectively.
Current authenticated membership/absence remain zero; no signed
transaction is treated as admitted, mature, sequence-validated,
or spendable based on an observed producer.

## Durable read-only recovery

`--offline-catalog` integrity-audits a previously created bounded
candidate evidence catalog using its independent read-only nofollow
loader. It may show immutable body/routed/header proof identity,
digest and declared root, but unbound audit is **not** source-rebound
authority. `--offline-fixture catalog-rebind` reconstructs all fourteen
original exact supported-body Candidate objects through the prior
sealed coordinator (no externally supplied trust or status) and
reopens an existing matching catalog. Wrong/partial catalog refuses.

`--offline-recovery` consumes only a previously created durable
progress and corresponding candidate catalog that match exact
independently pinned source sets [original row8],
[original rows7,8] and [original rows6,7,8] with immutable replay
clock1798150300000. It calls existing `tn10_sync_progress.reopen`,
which replays recorded original evidence events, validates source pins,
manifest chain and catalog exact candidate set, and compares recovered
checkpoint pin, route status and progress. The query then binds
the recovered opaque coordinator and independently obtained exact
current header preimages. It cross-checks both route rosters and
catalog digest/count, and demands the target's actual WriteBlocked
gate from reopened candidate data.

Status includes actual generation revision/digest, catalog digest,
source pin, target identity, conditional window anchor/suffix/deficits,
route high-water/next-fresh-route suggestion, exact outstanding
route statuses and their historical-only interpretation. It cannot
reuse a recovered route, import the partial numeric cache, authorize a
resume, accept a block, or write a UTXO. This command is read-only; it
does not call recover_pending, initialize, commit, or repair. If
the progress/catalog pointers disagree or independently verified
source is missing, it refuses. For the small recovery pool, the
original251 transaction evidence join is not available and this is
explicitly reported, not represented as zero unresolved requirements.

## Reproduction

`generate.py --check` binds exact prior fixture manifest, actual
configure-genesis receipt, pure protocol source SHA, original fixed
header bundle and independent three-source recovery commitments.
Temporary generated fixture code is derived from the prior independently
checked original coordinator generator; it is not duplicated in the
source package. `test.sh` stages actual dependencies, uses pinned
Blood compiler and Clang native toolchain, checker/lint, VM genuine
genesis and native full query test. It builds the actual native
Linux executable, then a **separate scratch-only setup executable**
for native CLI smoke against prior actual fixture catalog and successful
durable replay. The query executable itself has no setup/commit
command. The smoke process compares every recovery/catalog disk
file digest before and after the native query commands. Set
`OUTPUT_BIN=/your/private/path/blood-tn10-query` to retain the executable;
default test workspace is temporary and cleaned. No network installation,
keys, signing, mining, funds, external sends or current consensus
state writes are required. Linux x86-64 test execution does not
claim verified Windows/macOS builds.

Fresh clean-checkout prerequisite: the original TN10 public body/source
receipt files are intentionally checkpointed as bounded verified ASCII
chunks, not committed materialized files. From this package directory run
`python3 ../tn10-transaction-evidence/materialize.py` before invoking
`generate.py --check` directly. The test script performs this prerequisite
automatically. The restored public-body-source.json must have SHA256
`14ee3f2d5d64ebdab0d2a10c1ffc2b38e3eadcb6f1ed9f41e0c1b26e63cf3801`;
source-receipt.json must have SHA256
`c2b3ec3f8c4ff9859b320cc19c610d17fb1e5d5ac6795d50b709c58f16808dc8`.
Materializer checks every chunk/compressed/plain byte length and SHA,
refuses different existing bytes, and requires no network. Do not add
materialized files to version control.
