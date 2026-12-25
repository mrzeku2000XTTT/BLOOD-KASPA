# Actual official configured-genesis pruning wire authority

Blood 0.0.22; Rusty Kaspa v2.3.0 pinned commit
`2607c4629fe3eddad4e957247c6955358fc96e04`. This is an actual
offline authority composition using the independently observed raw
application frames from a separately launched checksum-pinned official
Rust **isolated, fresh Testnet-10 genesis** reference instance. No
public peers, new networking, mining, current ordinary consensus
admission, database import, or funds. It consumes the actual wire
transcript, not preconstructed proof lists or flag-filled receipts.

## Observed reference data

- [peer-pruning-wire-sync/ACTUAL-GENESIS-PROOF.json](../peer-pruning-wire-sync/ACTUAL-GENESIS-PROOF.json),
  SHA-256 f1a4bd39db5ad68242619448e8b33fffdc78030885b6ac397251aca7ed6d9b8e.
  Actual v11 field64 proof stream, route71: exactly 251 singleton
  chunks descending from level250 to level0, one unique canonical
  configured genesis; actual field65 proof Done. Actual field25
  empty UTXO chunk and field34 Done. Every raw frame independently
  protoc checked by the prior official reference harness.
- [peer-pruning-wire-sync/ACTUAL-GENESIS-REFUSALS.json](../peer-pruning-wire-sync/ACTUAL-GENESIS-REFUSALS.json),
  SHA-256 9316054909d53ad05b179c2fdf372a46c4d9b43e70114e3c11931d5ab54d1cd1.
  The actual separate trusted-genesis reference exchange returns a
  field47 partial pruning-points list (response route73, exactly
  configured genesis canonical header), then Reject22. Separate
  SMT genesis query returns Reject22; v10 proof query returns
  Reject22. These are independently observed explicit source
  refusals, **not** successful trusted sub-DAG or SMT streams.
- Isolated reference binary SHA-256
  1f5a7f21727488f0b579fd996a6b900c228a01a751fd05d9465c79cce4c80899
  from pinned release archive SHA-256
  f5a1c54264bf7f663c71e3bb015b0224f4f02a19df6ef85f19fae68272c0752a.
  The prior harness recorded independent actual official-source log
  witnesses and exact application frames; this package does not launch
  that reference process again.

Pinned primary source:
[chunked proof serving](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/flows/src/v10/request_pp_proof.rs),
[UTXO serving](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/flows/src/v10/request_pruning_point_utxo_set.rs),
[trusted data](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/flows/src/v10/request_pruning_point_and_anticone.rs),
[SMT serving](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/flows/src/v10/request_pruning_point_smt_state.rs),
[genesis trusted-set refusal in pruning proof manager](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/pruning_proof/mod.rs),
[genesis SMT refusal](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/virtual_processor/processor.rs),
[v10 protocol refusal](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/p2p/src/common.rs).

## Strict actual wire-to-root composition

`kaspa.genesis_wire_pruning.verify_capture(seed, capture, independent_capture,
expected_genesis, expected_proof)` takes the actual immutable
`kaspa.genesis_bootstrap.Bootstrap` and public `Capture` raw record.
Exact replay groups: 252 proof frames (251 data + Done), two UTXO
frames, two trusted-refusal probe frames, one SMT-refusal probe
frame and one v10-proof probe frame. Total **258 selected application
frames from the four separate successful official reference probes**
(normal-v11 proof/UTXO subset plus three separate negative probes).
Per-frame bound1024 and aggregate bound256 KiB. Exact private local
capture hash envelope KBGPW001: ASCII 8-byte magic, little-endian
u64 protocol, route, then five ordered group counts as u64 and each
raw frame encoded u64 length + exact bytes. This independently
pinned local digest binds order and exact records, not remote peer
credentials or historical timestamps.

Actual independent capture pin:
`5d6cf5a03ffa4612bc9c9c833af2455495e5be8aed3bd47c0549b4b9d88fe39b`.

1. Require v11 nonzero proof route and exact independent capture pin.
   Open prior sealed `pruning_history.open_genesis` from actual
   configured immutable TN10 local state. Verify exact canonical
   genesis header/body and empty root with independently expected
   genesis pin
   `963eeee62c9863004d3dee469d7c4d00fd69c0a6ed216a835f9d5633b186d44d`.
2. Verify actual negative probe frame types/routes and canonical
   configured genesis partial history. Exact Reject protobuf reason
   must match source: local pruning point is genesis; cannot export
   SMT metadata for genesis; v10 cannot serve chunked proofs. No
   trusted-set completion, no SMT import, no fabricated metadata.
3. Replay every observed raw proof envelope through actual prior
   sealed `kaspa.pruningwire.ProofSession`: strict order, request
   and response route, one data chunk at each 250..0 level, unique
   canonical header, terminal Done only at end, then actual opaque
   `ProofReview`. Replayed monotonic timestamps encode record
   order under session timeout rules, **not** a claim to original
   measured wall-clock timestamps.
4. Derive challenger proof header and every level row from actual
   decoded ProofReview. Independently construct defender from pinned
   configured local genesis, not the challenge. Require exact
   canonical header bytes and 251 singleton level memberships.
   Compute actual prior KBPRF001 proof fingerprint and KBAUT001 seal,
   compare independent expected seal
   `f9d5a8fc97ba41b4f6c7b9bcc6e8bb179c89a5910f95e686ac59edafab12402e`.
   Invoke actual prior `authenticate_compare` with both immutable
   Genesis anchors, full pinned policy (M1000,K124,max250) and exact
   genesis DAA branch; both computed pins must match, no lab
   projection, comparison reason DefenderGenesis and import=false.
   This is a configured-genesis exceptional proof, not an ordinary
   mined-header proof, superior current chain, or adoption of another
   node's history.
5. Replay exact observed empty-UTXO stream through prior sealed
   `UtxoSession`, independently accumulate MuHash, require exactly
   one empty chunk, no ACK, zero rows, exact Done and root match
   against the verified configured local genesis header:
   `544eb3142c000f0ad2c76ac41f4222abbababed830eeafee4b6dc56b52d5cac0`.
6. Use actual wire-decoded canonical genesis header in strict previous
   `check_apply_layout(.PinnedTn10,…)`, with independently verified
   local configured genesis canonical body. Recheck body Merkle,
   one-row completed selected-parent chain and cutoff/shortcut
   both equal the configured genesis. The local genesis body and
   state originate in the independent configured bootstrap; the
   official negative trusted-set/SMT exchanges do not supply them.
7. Return opaque private `Root` carrying only that configured
   GenesisState and exact positive/negative evidence Report.
   `local_state_at(root,id)` succeeds only for the exact immutable
   configured genesis f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370.
   In particular actual distant current pruning reference
   640d362f902a8e47d751f41114261adf63347495ca829e9324a64de54d7177a5
   refuses MissingHistoricalAuthority. Root and its issuer helpers
   are sealed; a public Report or recomputed expected pin cannot
   bypass actual semantic checks or make an ordinary-state authority.

The official wire package manifest inherits a filesystem-capable
dependency for its unrelated snapshot importer. This package's
verification functions require **no runtime effect capability**,
do not call that importer, do not read/write files or contact a
network. Test staging carries exact existing sibling production
source, deduplicating only byte-identical copies and the unused
peer-stream service manifest in the temporary offline workspace.

## Verification and remaining current proof gap

The independent Python generator separately decodes actual protobuf
wire varints/field boundaries, route, exact genesis canonical hash
preimage on *every* observed proof level, exact terminal empty
messages, all actual negative reasons and partial trusted history.
It independently computes expected proof fingerprint/seal and local
genesis/capture pins. No expected proof headers are made from the
actual input's claims. Source hashes and group digests recorded in
source-receipt.json; deterministic generator --check passes.

Actual Blood: **7/7 VM and 9/9 native**, compiler check clean and
zero lint findings; four separate external-package forgery/refusal
probes. Negative controls include caller self-repin of reordered
proof levels and duplicated level frame, wrong route, altered or
substituted probe frame, wrong independent capture/genesis/proof
pins, v10 protocol, missing proof frame, actual UTXO Done before
data, cross-network genesis, and actual current pruning-point lookup
through the genesis-only authority. No tests mine or use public peers.

Current non-genesis import is not established. All captured 251
current canonical headers have a declared pruning reference absent
from that source, and actual authenticated processing pruning
point, complete DAA/PMT/accepted predecessor context, full selected
chain and accepted sequence/SMT/UTXO state are unavailable. A
single missing public header, even if fetched from read-only REST,
does not supply the pinned full 251-level MLS proof or trusted
sub-DAG/state. Official v2.3.0 proof serving is the P2P
RequestPruningPointProof flow; no ordinary current proof fixture from
an official public dataset is present in this checkout. Existing
historical Go-reference archives are explicitly skip-PoW. A genuine
reference capture of a non-genesis pruning proof, trusted data,
authentic chain/window context and matching state snapshot is a
distinct future prerequisite. No new public network activity is
performed or implied by this source.

Reproduce with pinned verified toolchain:
~~~sh
python3 generate.py --check
python3 run_tests.py /path/to/blood vm
python3 run_tests.py /path/to/blood native
python3 run_tests.py /path/to/blood privacy
~~~
