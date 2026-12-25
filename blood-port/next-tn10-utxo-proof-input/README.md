# Bounded pruning-UTXO targeted input evidence

Independent native Blood continuation of the stable TN10 North Star.
Pinned Rusty Kaspa v2.3.0 commit `2607c4629fe3eddad4e957247c6955358fc96e04`.
This is a read-only preparation module for future authenticated
accepted-past UTXO contexts. It is **not** approval of a current pruning
point, full historical validation, snapshot import, spending or sync.

## Exact pinned protocol

The existing actual native receiver observer is reused unchanged:
- Field 44, RequestPruningPointUTXOSet, requests one concrete point hash.
  Responses use blank request/response IDs; the stream has to belong to a
  separately bound peer/session in a future live implementation.
- Field 25 is a chunk of nested OutpointAndUtxoEntryPair rows with
  TransactionId, u32 output index, u64 amount/DAA, script bytes and u16
  script version, bool coinbase and optional 32-byte covenant identifier.
- Sender `request_pruning_point_utxo_set.rs` checks the expected pruning
  point on every fresh consensus read, sends 1,000 records at most, sends
  field 33 continuation request handling after each 99 chunks, and only
  after that window boundary checks final short chunk, then emits
  field 34 Done. Field 27 UnexpectedPruningPoint aborts.
- Upstream `streams.rs` waits up to 120 seconds per response and requests
  next window after each 99 decoded data messages, including a final
  short one. The existing observer already encodes these phases and caps.
- Actual consensus key is 32 raw ID bytes + minimally encoded little
  endian u32 index, at least one index byte. Lexicographic stream order
  differs from numeric index order. Physical DB store prefix is not part
  of this logical key. MuHash canonical element uses a fixed four-byte
  index, DAA, amount, coinbase, script-version/length/bytes and optional
  covenant bytes; do not confuse it with compressed DB key ordering.

All eight official source documents below are SHA-verified in the local
oracle, no network I/O. Existing Blood observer and codecs are pinned to
their exact prior implementation. The test harness stages only the actual
UTXO observer suffix and shared helpers from that source, and the exact
outer envelope, nested chunk, storage key and MuHash modules. No existing
runtime changes. Production callers can use the complete prior observer.

## New behavior

`start(point, declared_root, targets, now)` creates an immutable-target
selection session over the *actual* previous `kaspa.pruningwire`
stream receiver. Accept only 1–128 unique exact target outpoints.
The session returns the existing exact field-44 message to prepare
but does not send an actual request. `receive_wire` decodes
and roundtrips the actual canonical outer and nested bytes, checks
in-chunk canonical ordering, computes canonical entry bytes for each row,
and passes the same exact message to the previous order/cadence/MuHash
controller. Retain only matched targets, in caller target order, not the
whole UTXO state. Selected canonical preimages bounded to 1 MiB,
plus their typed-record copies; only one decoded chunk and previous
observer key/accumulator need be materialized. Any adapter or observer
failure invalidates all collected results. `request_next` delegates to
the same real pacing observer; no live send. Complete requires actual
Done and the full streamed MuHash equal to the independently supplied
declared header-root bytes. Only then expose conditional content
presence/absence relative to that root; never assert authenticated current
membership or absence. The raw diagnostic `inspect_chunk` makes no
root/completeness claim. The strict canonical roundtrip is a local subset,
not a statement that Prost rejects other legal field orders.

`fixed_point602` is a separate immutable historical archive fixture
path: requires the exact existing verified point602 frame pin
`146bb01f670143fda69ad7a1b9f14148d6c75d535a3776d91e7fb327c145e47e`,
uses the original archived point hash/root and verifies the full 987-row
stream with the actual observer. Only then sets
`fixed_archive_fixture_content=true`. Provenance: prior independent
accepted-state replay of actual normalized public Custom450 Devnet
skip-PoW fixture (603 original header/body roots and 391 signature
verifications), not a captured current peer's snapshot or MLS-authenticated
Kaspa TN10 history. This module rechecks that fixed source frame pin, full
MuHash and selected content; it does not repeat or claim the prior complete
historical consensus proof. All current/spend/import flags remain false.

## Reproduction and proof

With Blood0.0.22, Rust1.95.0 and native compiler available locally:

    python3 -B verify.py --upstream /path/to/pinned-rust-source --native

Actual independent Python parser reconstructs all 987 original typed row
preimages and compares exact historical fixture state-digest pin
`ffe22de1d3095d116e1a474a40820446248517f678798ecfe59df3d932e5f081`.
Actual compiled pinned Rust `UtxoKey::from(TransactionOutpoint)` and
`AsRef<[u8]>` method bodies (typed public fixture stubs; no full
RocksDB or Rust node build) match all 987 canonical DB keys. VM and
native parse real original 987-row chunk, select three real keys across
first/middle/last rows, and verify their exact canonical entry bytes.
A missing fourth target produces no current absence claim. Both engines
refuse duplicate/reversed actual rows, one actual original row prefix
with full archive root mismatch on Done, duplicate request targets and
altered archive framing, and replay the original previously captured
isolated official TN10 reference empty-genesis data chunk and Done.
Native also completes the full original archived 987-row MuHash with
requested-order outputs and conditional absence for the fourth query.
No new 99-chunk non-genesis history capture; pacing is reused prior code,
not independently revalidated by a giant synthetic transfer here.
No peers, mainnet, signing, keys, funds, mining, storage writes or
snapshot adoption.

Source SHA pins in verifier:
`protocol/flows/src/ibd/streams.rs`,
`protocol/flows/src/v10/request_pruning_point_utxo_set.rs`,
`protocol/p2p/proto/{messages,p2p}.proto`,
`protocol/p2p/src/convert/{messages,tx,utxo}.rs`,
`consensus/src/model/stores/utxo_set.rs`.
