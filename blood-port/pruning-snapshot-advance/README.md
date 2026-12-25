# Pruning snapshot → one synthetic successor state (offline durable lab)

V0.10. Actual integration of prior `pruning-snapshot-evidence`,
`pruning-trusted-staging`, `block-state-commitment`, its actual
`accepted-tx-state`/MuHash/transactional journal dependencies. Only
**explicitly synthetic lab** successors with the artificial declared
target 0x2100ffff are accepted here. No real funds, wallets, keys,
signing, peer network, live adoption, consensus DB, or public release.

## Source contract and scope

Pinned Rusty Kaspa 2.3.0:
- `protocol/flows/src/ibd/flow.rs`: pruning snapshot accepted after
  trusted headers, independently validated proof/context, SMT and UTXO
  stages; subsequent body receive is not itself consensus state advance.
- `consensus/src/pipeline/virtual_processor/utxo_validation.rs`,
  `consensus/src/processes/transaction_validator/tx_validation_in_utxo_context.rs`
  (see inherited accepted-tx/block-state package READMEs for exact pinned
  state/accepted-order paths): accepted transactions from candidate past
  and independent contextual validation, not replay of candidate's own
  body. Prior implementation preserves that distinction and checks the
  selected predecessor/source relation and supplied DAG.
- `crypto/muhash/src/lib.rs` and UTXO serialization in pinned consensus
  code: exact MuHash state commitment and prior independently verified
  implementation, including canonical input rows and full root rebuild.
- Prior `storage-revision-replay`, `storage-journal`,
  `journal-state-replay`, `committed-utxo-replay` implement finite
  canonical local physical key/value images, exact revision/witness
  matching, append and recovery. **Local lab files, not Rust RocksDB
  format** or its transaction manager.

## Actual composition

1. `Source` identifies trusted-stage/pruning-snapshot artifact paths and
   fresh real proof-accepted Bridge seed, independent digest-bound prior
   staging/snapshot authority. Every storage action reopens actual
   `pruningsnapshot.reopen`, replaying prior persisted trusted stage,
   subsequent header/body/UTXO flow and exact independently pinned
   whole-bundle hash. Extracts the actual canonical UTXO artifact, rechecks
   exact header hash/root, canonical prior wire, actual UTXO importer
   and entire MuHash. Reopens actual trusted stage and binds the exact
   full trusted pruning block wire and canonical header. Original
   source is immutable. `Anchor` is opaque, not user-supplied rows.
2. Caller supplies artificial Candidate (target, ordered source blocks,
   accepted transactions and exact prior input records, complete claimed
   DAG/context) and independently supplied Authority. Requires explicit
   lab-only, accepted-order/scripts and complete external consensus
   context flags; exact independent anchor digest, predecessor hash/root,
   target hash/root, complete intent digest and before/after physical
   image digests. These are externally vouched claims, **not**
   cryptographic/script/finality authentication; dishonest caller could
   lie. This module does not independently establish spend permission.
3. Intent SHA-256 includes exact anchor bundle/destination/source wires,
   every accepted transaction wire/ID/full hash/fee/prior UTXO bytes,
   source membership/order references, complete supplied DAG rows/edges,
   expected DAA/difficulty/work/score/merge size/timestamp samples and
   local marker. Supplying a different selected block, order, context,
   witness or metadata invalidates the independent intent. Source 0 must
   equal actual durable trusted pruning full block **byte-for-byte**.
   Actually decoded candidate/source headers must use artificial
   LAB_TARGET and exact canonical predecessor/claimed target root.
4. Actual inherited `kaspa.blockstate.review` checks full target/source
   canonical headers, body Merkle/isolation/declared synthetic PoW,
   contextual subset and selected parent, supplied mergeset membership,
   independently authenticated accepted refs and exact canonical
   transactions. Actual inherited `blockstate.prepare` runs actual
   accepted-state transition, independently recomputes before and
   incremental after MuHash and full rebuilt after root, compares
   header roots, validates exact full physical images, creates journal
   plan. Local selected-chain indexes 0/1 are **anchor-relative**, not
   actual consensus selected-chain indexes; marker includes base bundle
   digest and relevant exact block hash/root. Original two-way index
   and entire finite UTXO witness checked by prior adapters.
5. Only after every independent authority/intent/image/root check does
   `initialize` create actual local checkpoint+WAL at two distinct
   new paths. This pair setup is **not atomic across two filenames**;
   interrupted setup with missing pair refuses any activation, refuses
   reinitialize over existing partial file, never auto-adopts unknown
   files. Caller must use separate scratch directory and explicitly
   reconcile. Source paths cannot be chosen as destination names.
6. `commit` rebuilds whole plan from original verified source, actual
   prior append WAL commit (bounded stable sector writes), verifies
   complete new root/revision/physical image by actual replay. Retry
   exact intended image idempotent. `inspect` returns review of old/new
   clean or incomplete-tail boundary and root/image, not advancement.
   `reopen` returns opaque Advanced only for exact clean after image;
   old/partial/foreign-tail states never activate. `checkpoint` requires
   clean after state and uses actual prior durable checkpoint/rotate
   protocol and readback. No automatic tail deletion. Original base
   must remain independently valid even after successful advancement;
   corrupt/missing base makes successor reopen refuse rather than
   advertise already-existing bytes as authenticated state.
7. All file operations require private trusted directory, stable
   ancestors, serialized single writer and no concurrent mutation,
   actual runtime stable write/read. No exclusive multi-writer DB,
   active pointer or arbitrary real-chain import. Scope one
   revision-0→1 state transition from the verified artificial pruning
   anchor. Multiple later transitions/competing branch consensus,
   genuine network target and full DAA/GHOSTDAG/finality/SMT/script/
   reward/covenant validation and consensus database application remain
   separate work. Local root parity is not a network-compatible node.

## Independent synthetic verification

`generate_fixtures.py` uses actual previous public synthetic pruning
fixture and independent standard-library BLAKE2b transaction ID/hash,
fixed header declared-target PoW oracle (zero nonce; no search/mining),
MuHash math/ChaCha20 oracle and Python exact physical snapshot/CRC32
encoder. Accepted order: predecessor synthetic coinbase and an entirely
artificial side-source v0 transaction consuming the prior repeated-byte
outpoint A (0x05 repeated 32, index 65535, OP_TRUE fixture). It removes one
artificial row, keeps B/C, inserts accepted synthetic coinbase and
artificial output. Candidate own coinbase body is checked but not
accepted again. No real payment, spend authority, or scripts/keys
used beyond synthetic fixture and independently supplied lab expectation.
Exact synthetic fee 100000 units and storage mass 111111; resulting
4 rows, initial 3. Independently generated exact full before/after
physical image 779/941 bytes.

Prior MuHash `0f01a4b376308a62b600a32a8429038ba76481370af09ce266e19390e3ae2c52`;
successor `6028ef09d3a3bbfb3a0ab68fadd94d8dd4c117ba23a1aa9237a3e049f216e819`.

Fixture regeneration byte-identical SHA-256:
- fixtures.blood: `d38bcfeebdb6061a26a4df1a391e49e358aa6119f60dd0bb8abb120cdb45218c`
- fixtures.json: `dbf1002377643441a2fda76297ba18f72bb2c6001cca4f7a8e5e08a5044684e0`

Blood 0.0.22: **4/4 selected VM, 9/9 native, compiler check passed, zero lint findings**. Four pure tests (actual canonical block review, independent
root checks, authority/digest and actual accepted-state transaction
transition), native full suite includes 5 additional host tests:
actual stable initial pair/commit/readback, independently exact
physical state and root, restart from reconstructed proof-seed, idempotent
retry/checkpoint and preserved original source; validly rehashed
artificial wrong successor root, source substitution, false independent
authority, wrong prior root/intent/image; prior source alias/missing/
corrupt and missing pair refuse. 32 deterministic sampled WAL prefix
cut checks plus actual persisted torn tail refusal, no silent repair.
Actual native SimFs proof→state WAL crash cut sweep **14 edges,
464 checks, all passed** (each verification reconstructs prior anchor
and independently computes old or new exact physical image and full
commitment). Simulation of runtime fault model, not physical power
loss testing. No live node, network adoption or DB import.

`python generate_fixtures.py`, `python run_tests.py /path/to/blood vm|native`
with dedicated workspace TMPDIR and staged native clang/LLVM 19.
Harness composes original byte-identical earlier source; deduplicates
prior identical canonical header and PoW/target definitions only in
temporary workspace, adapts temporary manifest dependency names only.
No earlier source or dependencies changed.
