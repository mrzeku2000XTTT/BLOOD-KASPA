# Root-bound native archival mempool lifecycle

New source-only composition of the existing native validated mempool policy/crypto and previously proven 64-shard durable archival UTXO store. All original source state is pinned public Rusty Kaspa v2.3.0 Custom450 Go-origin archive (skip-PoW). This is **not a synchronized current network or historical observed mempool**; ready/orphan are counterfactual local fixture states. No keys, signing, wallet spending, submit, public peers, current state activation, or new storage engine. The previous mempool/UTXO/transaction verification source remains unchanged.

## Lifecycle architecture

`lifecycle.blood` stages inside the existing `kaspa.mempool_validation` package, using prior opaque native `ArchiveIndexedDisk.Witness`, `Bound`, `ChildProof`, `FullState`, `Pool`, and Candidate. No caller flags confer authority.

- `open_archive_mem(path,witness,initial_child_proof,policy)` **reopens actual durable marker**, restores every actual typed row from disk, checks header identity/root/count and fully reconstructs the availability proof from these persisted rows. Seeds observed accepted transaction IDs from actual, sealed initial acceptance interval; does not assert knowledge of every previously accepted transaction.
- `observe_archive_mem(session,raw)` reopens the same head and refuses stale generation, canonicalizes actual public original transaction with existing parser, validates exact prior fixture availability, maturity, storage/compute/transient mass, signature and relay policy using existing code; mutates only immutable cloned local pool/track state. Uses RBF forbidden, allows fixture orphans, bounded 32 observed candidates. Rejects accepted/duplicate/conflict/policy errors. An accepted observed I.D. is not an implicit live acceptance.
- `recheck_archive_mem(session,next_witness,next_bound,proof)` accepts only an **already committed** real adjacent durable revision, exact previous marker pin and preserved old generation, and matching actual selected ChildProof in forward or reverse direction. Original native archive store performs physical commit separately; this module never writes the UTXO or active marker. Reopens all new persisted rows, obtains a fresh root-specific complete availability proof, reconstructs accepted registry from at most four sealed observed proof intervals (drop only matching latest proof on rollback), then revalidates every previously tracked local transaction. Known accepted IDs are removed from pool but retained as observed candidates so a true selected rollback can revalidate them. Distinguishes accepted ID and actual archive full witness hash, rather than attributing a potentially different same-ID signature to source. Ready/orphan classification always comes from actual root-specific prior validation, unknown fee stays absent. Rejected-on-recheck remains explicitly tracked with reason, never a hidden loss; no fabricated provisional parent outputs.
- Internal invariants check unique IDs/full-byte consistency, ready/orphan/accepted/rejected classification, exact live *fixture* owner-map membership, no accepted ID simultaneously ready/orphan, missing keys, pool bytes and entry counts before returning. Review rechecks real durable head and exposes original root, revision/generation, observed intervals, exact tracked state and fee/mass/missing diagnostics.
- The session is ephemeral memory. Cold open reconstructs current *archival* disk state and starts an empty tracked pool; no claim of a durable transaction-pool journal or full crash-resume. No concurrent writer synchronization beyond actual generation/marker checks; serialized isolated fixture environment. Not a general reorg/inventory implementation: direct supported actual prior selected-child transitions and observed reverse paths only, bounded by existing archive storage and proof rules.

## Actual native route

Prior independently validated root/body source fixture derived from original archive `goref_custom_pruning_depth/blocks.json.gz`, SHA256 `b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970` (skip-PoW). Existing native proof `5000` accepted exactly ordinary source4996 and source4995, fee1 each. Original row4996 state has both inputs; original row5000 state has consumed them. Actual row5000 own source has an input available on both roots and is not in either observed acceptance interval. Earlier original row1984 candidate's input actually absent from both late roots; represented only as a deliberately counterfactual fixture orphan. Original row4994 transaction is already part of actual previous child4996 acceptance and must be refused at local ingress. All source canonical bytes and original IDs/full hashes from public original fixtures; no new signing or fabricated mutating witness.

| Durable revision | Original archive row | Restored UTXOs | Observed accepted intervals / IDs | Locally ready | Fixture orphan | Tracked accepted |
|---:|---:|---:|---:|---:|---:|---:|
|0|4996|6816|1 / 4|3|1|0|
|1|5000|6820|2 / 6|1|1|2|
|2|4996|6816|1 / 4|3|1|0|
|3|5000|6820|2 / 6|1|1|2|

All three ready transaction signatures/fee1 were checked at original rooted context under permissive lab policy, not claimed to satisfy current relay fee floor. The orphan's fee is unknown. Actual accepted source full hash matches exact original tracked witness in test. Both tracked accepted candidates restore ready on real rollback after consumed inputs are restored. The unaffected ready candidate remains ready and the actual absent input stays orphan. Real durable forward/reverse commits use existing 64-shard WAL/manifest; every transition reopens from storage instead of carrying old prestate. Native tests reject stale old session inspection/observation, mismatched ChildProof, duplicate recheck same generation, wrong initial accepted candidate, duplicate local observation and confirm freshly reopened current archive marker state. Final cold fixture open explicitly has zero tracked entries and only one supplied observed acceptance interval (2 IDs).

## Reproduction

Pinned Blood0.0.22 and native LLVM/Clang19. Original upstream public corpus and prior compressed fixtures, verified source and staged pins; independent `generate.py` checks all expected original transaction preimages and source proof receipt facts. Materialize prior canonical fixtures before the source-only stage:

```sh
python3 blood-port/cli-replay/fetch_public_corpus.py
TMPDIR=/path/to/isolated/workspace blood-port/archive-mempool-lifecycle/test.sh
```

Native test requires temporary Fs and Env for host test fixture dirs, not public network. Running in isolated no-network namespace was independently verified. Source-only stage creates a fresh disposable workspace, reuses exact prior pinned sources; no prior package edits. Compiler-only external boundary probes never execute suspicious source. The test driver is not the active native node, no deployment or public sync authority.
