# Sequencing commitment short-message primitives (Blood, v0.7)

This package ports a limited portion of Rusty Kaspa v2.3.0's `consensus/seq-commit/src/hashing.rs`: fixed-width hashes over caller-supplied **public** identifiers, digests and numeric context fields. It does not produce, verify or synchronize the consensus state that those digests represent.

## Interfaces

- `lane_key(lane_id)`: exactly 20 lane-ID bytes.
- `activity_leaf(tx_id,version,merge_idx)`: 32 raw identifier bytes, little-endian u16 version and little-endian u32 index; no transaction parser or acceptance rule.
- `lane_tip_next(parent_ref,key,activity,context)`: four 32-byte inputs.
- `mergeset_context_hash(timestamp,daa_score,blue_score)`: three little-endian u64 values, in that order.
- `activity_root_hash(inactivity_shortcut,lanes_root)`: two 32-byte inputs, using the distinct activity-root domain.
- `branch(left,right)`; `payload_and_context_digest(context_hash,payload_root)`, `seq_state_root(activity_root,payload_and_ctx_digest)` and `seq_commit(parent_seq_commit,state_root)`: pair hashes, each requiring two 32-byte digests. These **compose supplied roots** and do not prove how the roots were derived.
- `activity_digest_lane(leaves)`: concatenated ordered 32-byte digests, empty returns 32 zero bytes, singleton returns itself, missing right sibling is a zero digest on every level. A real zero child is present. The prototype bounds input to 65,536 bytes (2,048 leaves); this is a local resource limit, **not an upstream consensus rule**. Its order and leaf-selection inputs are caller supplied.

All return `.Some(32 bytes)` for valid input or `.None` for invalid lengths/local budget. This package deliberately has no host capabilities, no secret-key API, no networking, and no signing.

## Domain and algorithm distinction

Ordinary Kaspa Merkle branches use BLAKE2b-256 with the ASCII public domain tag `MerkleBranchHash`. Sequencing commitment branches use *BLAKE3 keyed mode*, with public ASCII tag `SeqCommitmentMerkleBranchHash` right-zero-padded to the 32-byte BLAKE3 key. Other primitives use their corresponding literal tags in `tags.blood`. They are labels for protocol domain separation, not secret material.

The short-message BLAKE3 compression is adapted from this archive's prior verified `transaction-codec/blake3.blood`. Only the 0–128-byte single-chunk path is retained; no arbitrary message or general hash API is exposed. The tree reducer mirrors the prior ordinary Merkle batch structure but uses the exact sequence-specific branch domain/algorithm. The supplied digest tree is not the active-lanes sparse Merkle tree.

## Scope and evidence

Still absent: acceptance ordering, active-lane SMT and database, transaction selection, context validity, activation rules, miner payload / blue-work encoding, inactivity shortcut derivation, proof checking, chain state and consensus verification. This is not a completed sequence commitment implementation, node, cryptographic security claim or production code.

Pinned local upstream source:
- `consensus/seq-commit/src/hashing.rs`: SHA-256 `e69eb032711b40df1f4524c3a2d165c821beedf92a689a4762e2c80ce192c46b`.
- `crypto/hashes/src/hashers.rs`: `752f6e6353b1316732e3141c8ac8a92094be70314e47ea83bb6dd68d5ca951c5`.
- `crypto/merkle/src/lib.rs`: `b426e604708756a1077c0bbfe24a5f3e985dec0d897335eee06de5f28ad6ae7c`.

`oracle.py` uses the earlier separate Python standard-library one-chunk BLAKE3 reference in `../transaction-codec/fixtures/blake3_fixture.py`, not generated Blood output. It checks 26 exact published upstream expected hashes (6 sequence golden values and 20 cumulative raw domain-hash values) and regenerates fixture source. The Rust crate itself was not executed here. Additional cases use independently computed expected values and negative constraints covering multi-level trees, zero/repeated leaves, endian/width values, changed order, differing tags, ordinary BLAKE2b versus sequence BLAKE3, malformed inputs, excessive inputs, and unchanged caller buffer.

## Reproduce

From this module, use the verified Blood 0.0.22 compiler and, for native lanes, authorized Clang/LLD 19.1.7 environment:

```sh
python3 oracle.py --check
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
blood check
blood test --engine vm
blood test --engine native --dev
blood test --engine native --release
blood lint
```

VM, native dev and native release each actually executed and passed all 50 test declarations. This is 50 distinct tests in three lanes, not 150 different tests. Type checking and lint succeeded. See VERIFICATION.md.
