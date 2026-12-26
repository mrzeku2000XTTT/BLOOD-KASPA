# Versioned singleton item fallback and migration policy

This distinct cap-free Blood package ports the original singleton
CachedDbItem key/fallback/action ordering of Rusty Kaspa v2.3.0
(commit 2607c4629fe3eddad4e957247c6955358fc96e04). It supplements the
earlier versioned-store-keys module: a singleton eagerly migrates on a
legacy read, whereas CachedDbAccess versioned rows merely return the
converted value without rewriting the physical row.

Pinned original sources are database/src/item.rs (CachedDbItem
declaration, clone, new, new_with_version_suffix, read, write, remove,
update), database/src/key.rs, database/src/registry.rs,
database/src/writer.rs and consensus/src/model/stores/virtual_state.rs.
Concrete VirtualState physical keys are legacy [28] and post-Toccata
current [28,1]; current version suffix is 1. The pinned VirtualState
store constructs this exact versioned singleton, initializes its
last-known-good cache through read, and publishes that LKG value
before its subsequent state-store write. This module ports only the
singleton policy, not VirtualState bincode or actual LKG/consensus
operation.

## Exact control and byte-key semantics

| Operation | Original observed lookup/action order |
|---|---|
| read warm cache | return cached value, no key probe / write |
| read cold live | probe exact live; decode current; cache |
| read corrupt present live | fail current decode, **never legacy fallback** |
| read cold legacy | probe missing live then exact legacy; decode/convert; put current; delete legacy; cache |
| read missing | probe live then configured legacy if present; miss |
| write | set cached value, put current only |
| remove | clear cache, delete current, then legacy if configured |
| update | cache/live/legacy source then operation, cache updated value, put current only |

Especially important: update through a legacy fallback does **not**
execute read's eager migration delete; legacy remains on disk. A
live-present/legacy-present state is therefore possible and original
read selects live. Even if live decoding fails, an existing valid
legacy row is not a fallback. The constructors also support plain
singleton, previous-version suffix, and exact same-suffix alias control
(the latter is not a recommended migration). Deletes remain distinct
ordered intents even if the two keys alias.

Opaque ItemLayout constructors plain(prefix), versioned(prefix,current,
previous), and virtual_state_layout() produce exact current and optional
legacy keys. Prefix may be at most 64 bytes; constructed key at most 65.
Snapshot contains at most 64 physical key/value claims and 64 independently
provided decode claims; each modeled value at most 262,144 bytes.
Duplicate physical or decoder keys, invalid widths/oversize, and a
decode claim not bound to the exact physical key and bytes refuse.
Missing decoder result for a present probed row is CodecBinding. A
present claim with canonical=None represents decoder failure, not absence.
The caller owns the actual decoder, legacy conversion, serialization
and update operation; the package only binds their reported canonical
byte representations to the physical source. It never proves those
bytes are valid VirtualState/UTXO/consensus data.

read_plan, write_plan, remove_plan and update_plan return an opaque
read-only Plan. report exposes ordered physical read keys and
diagnostic action intents (kind0 put, kind1 delete, kind2 cache
set/clear), decoder origin and result. update_plan binds the caller's
old canonical input to the actually selected source before accepting
the caller-supplied encoded result. This is not an updater/DB writer.
No physical actions or cache mutations are performed by this package.

## Failure order, not recommended physical publication

Original read migration publishes two separate operations: successful
put followed by legacy delete. Simulated put failure leaves the old
row/cache unchanged; failure of the later delete leaves both rows and
no newly cached value. Original write/update updates its cache before
attempting put; therefore a simulated failing put can leave the
attempted value cached while physical bytes remain old. Original
remove clears cache before deleting physical keys; partial failure can
leave legacy or current rows. These are observed exact original
action orders, not a claim that a real RocksDB transaction is atomic.
A future Blood production store must model whole durable atomic
publication and avoid advancing visible cache/LKG before that succeeds.
Do not execute these diagnostic order steps as independent irreversible
operations in a real node.

## Independent original method differential

generate.py extracts exact original CachedDbItem declaration and impl
(including clone and all six operations above), DbKey constructors,
registry numeric enum, original DbWriter trait, concrete VirtualState
suffix. It compiles unchanged original Rust method bodies in Rust
1.85.1 with a std-only in-memory adapter: exact key point lookups, ordered
BTreeMap physical model, mutex, RwLock adapter, explicit synthetic codec
tags and synthetic fail-at-N put/delete. A separate deterministic Python
model creates every case and expected trace; original compiled output
matches all 180 including key construction, result/decoder outcome, read
order, attempted put/delete bytes, final cache and final synthetic rows.
Of these, 56 actually exercise instrumented in-memory I/O failure.
Cold/warm, legacy/current/coexisting/corrupt/missing, prior suffix,
ordinary item, alias, update and no-op deletes are covered.

Blood native and VM reproduce the same 180 traces (12 grouped tests)
plus a bounds and forged codec/operation-claim test. Test-only simulate
is private, mutates only local synthetic vectors, and does not touch
filesystem. No actual Rust bincode/serde, RocksDB, DB read failure,
serializer failure, cache concurrency, process crash, power-loss,
physical write, live node or real consensus migration is tested in this
package. Synthetic old/current decoder tags are deliberately not valid
Kaspa state bytes. Original source extractor/codec adapter use no
external crates or package download.

## Reproduce

Use verified Blood 0.0.22 with supported native compiler, and local
Rust compiler. Run BLOOD=/path/blood RUSTC=/path/rustc ./test.sh
NEW_SCRATCH. The script checks all original source hashes, recompiles the
original extracted methods, compares Python and original trace bytes,
regenerates the source-only synthetic fixtures, and runs check/lint,
13 VM and 13 native tests, plus four failed external compiler attempts
to forge/call private layout/plan/test helpers. See VERIFICATION.json.
