# General immutable active-lane sequence state

This bounded pure Blood implementation factors KIP-21 sequencing from
the earlier two-lane archive-specific adapter into reusable engine
kaspa.active_sequence. It supports up to 64 distinct lane keys, 256 ordered
merge sources and 2048 accepted activities, with up to 1024 unpruned
selected-chain markers. These are laboratory limits, not network parameters.

- engine(finality) builds all 257 exact domain-separated empty subtree hashes.
- smt_root accepts distinct nonzero 32-byte leaf hashes and keys; sorts them,
  splits by MSB at each true branch and collapses singleton subtrees using
  the exact full-key collapsed-node domain.
- chain_origin accepts caller-asserted origin header id, timestamp and sequence
  commitment; starts at score zero with empty lane tree (not virtual
  post-genesis state). An arithmetic seed, not arbitrary genesis verification.
- advance(engine,parent,block,ordered_sources) computes a new immutable
  selected-parent branch. It checks first source is selected parent, accepted
  ordinal order, selected coinbase first, no other accepted coinbase,
  duplicate source/accepted identities, and internal bounds. Accepted
  authorization itself must come from the validated caller.
- Globally indexed activities group by lane ID and reduce with the exact
  Merkle convention. Live parent tips reused; expired/new lanes anchor to
  actual parent sequence. Untouched live lanes retain their old last-touched
  score. The cutoff is inclusive at current blue minus F.
- The inactivity shortcut is derived internally from selected parent's full
  unpruned ancestry, latest score <= current-F-1, falling back to origin.
  Source payload leaves include each merge member even if every candidate
  declined. Context timestamp comes from selected parent.
- Branch snapshots can be independently reused for forks; no mutable
  anticone lane state leaks into sibling. require_commit compares a
  calculated hash, not transaction or block admission.

Source: Rusty Kaspa v2.3.0 commit
2607c4629fe3eddad4e957247c6955358fc96e04,
consensus/seq-commit/src/hashing.rs, crypto/smt/src/tree.rs, and
consensus/src/pipeline/virtual_processor/{utxo_validation,processor,bounds}.rs.

The original archive test uses actual public bodies and independently
calculated accepted source rosters from earlier/later transaction replay
reference receipts. It calculates all 320 original sequence roots, including
real divergent selected-parent branches and inactivity shortcuts without
caller-supplied lane state. Separate synthetic cases exercise more than two
lanes and expiry/reactivation. This is sequence arithmetic only; actual
script, accepted state, reward and context are separately composed by
archive-ordinary-replay-later. No live admission, signature generation,
private keys, nonce search, network peers or persistent writes.

## Fresh public checkout

Before regenerating fixtures, restore the dependency's exact deterministic
compressed public receipt (existing matching files are preserved):

```sh
python3 blood-port/historical-transaction-replay-later/materialize.py
```

This restores the original independently verified source receipt used by
the fixture generators. It is not a runtime dependency of the Blood engine.
