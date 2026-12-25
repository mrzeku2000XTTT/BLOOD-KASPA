# Original archive consensus-to-node history bridge

Read-only bounded handoff from the already sealed 320-row native archive
replay. No second context reconstruction, storage driver, journal or network.
open(seed,source) runs the actual archive replay once, bind_verified accepts
an existing sealed proof and its exact source bytes. Both bind original
header/body Merkle and every identity/sequence to actual immutable branch
markers. Scope is original Custom450 skip-PoW offline archive only.

Public APIs in kaspa.archive_history:
- block(row), by_id(id), count: all 321 rows including genesis. Returns actual
  header and body wire/canonical full transactions, hashes and body Merkle,
  selected parent row/id, direct parent ids, actual roots/sequence, scores,
  work/bits/timestamp. Exact merged roster available for 212..320; earlier
  unavailable field explicit (not guessed).
- selected_chain(row), selected_children(row) derive actual selected history.
- state_rows and outpoint: complete immutable typed records row0 and
  rows211..320. Earlier non-genesis typed snapshots unavailable, not empty.
- checkpoint: independently rebuild exact MuHash and canonical local
  SHA256 receipt ordering original UTXO preimages by raw txid, numeric
  output index. Receipt also binds block id/row, selected parent identity,
  DAA/blue/timestamp, actual UTXO and sequence commitments and body Merkle.
- state_diff(from,to): exact keyed additions/removals, including same
  outpoint but changed DAA or other value as remove+add. Cross-branch
  transitions can be represented, but do not imply consensus approval.
  Independently apply and revert the typed state, verify both original
  roots and exact complete sets, then hash local direction-bound receipt.
  Diffs exceeding the existing 256 rows per side fail closed. This is
  not a persistence engine or proof that storage supports all 422 rows.

Use checkpoint_rows, checkpoint_state, checkpoint_block, checkpoint_id and
before/after/diff/diff_id to hand off a sealed state or reversible diff to a
separate node storage layer. All local digest records are explicitly domain
separated SHA256 (tag + NUL + canonical binary receipt) and not Kaspa protocol
hashes. No caller-supplied UTXO rows can manufacture History/Checkpoint/Receipt.

Pinned original archive SHA256 b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970.
Reproducible generate.py --check, test.sh. No live/mainnet claims.
