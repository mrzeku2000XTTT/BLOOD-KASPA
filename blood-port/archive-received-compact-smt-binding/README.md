# Received compact archived proof + original KIP21 SMT state binding

Archive-only composition of an actual isolated native 456-event complete
pruning/ordinary IBD stream, actual received original point206 compact proof,
and actual received root-backed UTXO snapshot, with the separately reconstructed
original point206 KIP21 SMT witness. The original Custom450 archive explicitly
skips PoW. The SMT metadata/chunk is **not** traffic captured on that stream,
nor from a current peer. The package neither performs actual SMT P2P traffic
nor imports or adopts state.

## Critical compact-proof limitation established

The independent original-source oracle derives exact point206 header,
selected parent203, and inactivity shortcut3 from the original canonical DAG
and selected-chain work/hash ordering. The already proven weighted
full-ancestry GHOSTDAG and reachability layout independently derive the same
selected parent and shortcut. Actual global header score204 and finality200
require the latest selected-chain ancestor with score ≤3; row3 has score1,
reached in 66 actual selected-parent links. The full ordered-chain audit digest
is `da6decd241433c65401c8a9f33a89915f7903f5f0dc7b128b2b599f9be191824`.

The actual received compact proof contains the canonical point206 and
parent203 headers, but **does not contain shortcut3 on any of its 255
levels** (actual proof level0 root34 has score33). The independent oracle
checks this directly in the actual received protobuf frame pool.
Thus the compact proof and snapshot alone cannot establish the inactivity
shortcut. This package uses the explicit, independently pinned **full
known original archive ancestry** to recover the exact missing shortcut,
rather than treating the compact proof header score threshold as ancestry.

## Cryptographic composition

The native gate recovers actual point and selected-parent headers from the
received compact proof, canonical re-encodes them, derives the full original
selected-chain shortcut, then encodes its exact canonical header independently.
It consumes the actual received UTXO fields25/34 from the same prior 456-event
isolated transport and the two reconstructed original SMT fields60/61, pinned
to the previously validated original mathematical witness. The original
schema/protoc oracle independently derives exactly the same header bytes.
All of these bytes together exactly reproduce the prior verified full-snapshot
pin:

`4e5b1b97a409d1f9450e1547274a88316d84183919ec8bbd70d70c6a3644f889`.

The **existing** KIP21 cryptographic state verifier and UTXO MuHash observer
check the snapshot root, actual canonical selected-parent sequence,
inactivity-shortcut sequence, metadata, individual lane proof, aggregate SMT
root and final accepted sequence commitment. No new crypto algorithm is
introduced. The new compact receiver state gate checks exact pins, the
absence of shortcut in compact proof, canonical header correspondence and
full original ancestry before invoking that existing verifier.

| Evidence | Actual verified value |
|---|---|
| Point206 | `7e8da42b8fc06848695a2146822144978af24edc3cbdc18554e58d9c60afd860` |
| Selected parent203 | `f0888af901611a3de3cbc72d64ac0dbc6a235738cf7fa542dd632eb612cec47f` |
| Inactivity shortcut3 | `fb73a28b138713edb53905771d9f1e10faeef72b27ebe1aa8ce533ae807b1f31` |
| Original point UTXO root | `1daf1e647c567efc8946989647ec121efa636710ab7bb94feba62efe844f35a1` |
| Original point sequence | `50524b2ef3e631876d0e5a80d3071c58c96d43174affc86b697314f816255f31` |
| Actual received UTXO rows | 198 |
| Reconstructed original active SMT lanes | 1 |
| Original SMT root | `89e27316bd419e77fc3f97f767c0221d36d08df4f360f7fa6e43771d4c6ec277` |
| SMT witness wire pin | `da61c8d87c5de8787d84f8f4a834c95a0dbc58b39d74adaf97cd882bece2b66c` |
| Actual UTXO wire pin | `4ad24eb34ec40b6345c671020a4421983b337ade301496f09631c56bc5c50f5d` |

The downstream joint binds the exact existing sealed complete archive
transport and received compact retained-layout reviews. Their actual point
root, sequence and typed-state digest remain exact. Peer-only PMT is still
incomplete; the earlier 134 independently pinned original ancestor
supplement completes all 109 new original reference header contexts. This
does not assert that SMT was received from the peer or that ordinary body
execution is complete. Wrong SMT independent pin refuses. A rehashed altered
lane proof and wrong shortcut are separately refused by the previous crypto
verifier itself, not only by a source-pin rejection.

## API and reproduction

* `kaspa.scalable_proof.review_received_compact_smt(Source,ArchiveDescriptor,
  CompactReview,data,utxo,smt,independent_smt)` returns opaque `ReceivedSmt`.
  `received_smt_report` diagnostic copy, `received_smt_state_link` previous
  sealed archive-only root and sequence link; adoption always refuses.
* `kaspa.archive_received_smt.bind_complete_smt(transport,layout,data,smt,pin)`
  binds exact prior opaque full actual transport + received layout and
  SMT cryptographic review. `report` and `archive_smt_state` expose
  read-only diagnostics/archival capability. No active consensus token.

Run with Blood0.0.22, verified native Clang/LLD and workspace TMPDIR:

```sh
python generate.py
python run_tests.py /path/to/blood check
python run_tests.py /path/to/blood vm
python run_tests.py /path/to/blood native
python run_tests.py /path/to/blood privacy
```

Source-only staging preserves all previous source files, reuses exact
canonical KIP21/sequence primitives, and adds only the archived state-verifier
prefix of the prior state gate and the exact full read-only current wire
observer SMT methods needed by KIP21. This does not create a current proof
gate. The actual full capture and previous verification receipt must be
restored exactly if compressed in a source checkpoint. The independent
generator validates the earlier actual native capture, reconstructs exact
original header wire via protoc, directly inspects the received compact proof
pool and validates complete original selected-chain order. Native replays the
same verified 456 actual events only; no new socket, mining, funds or full
archive-state replay.

Final verified results: native1/1 (actual 456 capture, received compact
proof/layout, root-backed UTXO, reconstructed original KIP21 witness, re-pinned
bad proof and false shortcut negatives); VM2/2 (including prior retained-layout
control); three external sealed-type privacy refusals; all three staged
packages checked and linted with zero findings. Exact independent generator
receipt reproduced. Whole existing actual transport pin
`1b36b3e3dcb772ef16afc367994d90261180fdcdd17041b73b3102a8d72c8249`.
