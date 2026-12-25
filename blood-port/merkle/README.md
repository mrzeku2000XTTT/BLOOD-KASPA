# Ordinary Kaspa Merkle roots in Blood

This offline, dependency-free Blood package computes the same kind of root as Rusty Kaspa v2.3.0's `kaspa_merkle::calc_merkle_root` over **already-hashed, ordered 32-byte values**. It does not parse transactions or determine which hashes belong in a particular block.

- `kaspa.merkle.root(leaves)`: concatenated digests in their raw byte order; returns `.Some(32 bytes)`, or `.None` if the length is not a multiple of 32. An empty list returns 32 zero bytes; a singleton is returned byte-for-byte.
- `kaspa.merkle.branch(left,right)`: requires two exact 32-byte children. Uses BLAKE2b with 32-byte output, keyed by the public 16-byte ASCII domain `MerkleBranchHash` (not a prefix or personalization field).
- `kaspa.merkle.matches_root(leaves,expected)`: compares computed bytes to a 32-byte expected root, returning false on malformed lengths. It is not an inclusion-proof or block-validity check.

Pairs are reduced left to right. At every level, an unpaired node's missing right child is 32 zero bytes, **not** another copy of the left child. A missing subtree is not first expanded into hashed zero leaves. A real all-zero digest included in the input is still a present child. The reducer uses one private scratch copy and never edits caller input. It is a batch implementation, not a streaming builder or validated node-facing resource policy.

## Reproduce

From this module with pinned Blood 0.0.22 on PATH:

    python3 oracle.py --check
    blood check
    blood test --engine vm
    blood lint

`merkle_tests.blood` is checked in, so Blood tests do not depend on Python at runtime. To refresh the generated test vectors after an intentional fixture change, run `python3 oracle.py` and review the diff. The independent reference uses Python's standard BLAKE2b and a recursively padded tree, not the Blood reducer.

## Evidence

Pinned sources: `crypto/merkle/src/lib.rs` (SHA-256 b426e604708756a1077c0bbfe24a5f3e985dec0d897335eee06de5f28ad6ae7c), `crypto/hashes/src/hashers.rs` (752f6e6353b1316732e3141c8ac8a92094be70314e47ea83bb6dd68d5ca951c5). Five cumulative-input MerkleBranchHash constants were taken directly from that upstream test; the synthetic tree-vector roots are independent Python results. Blood's BLAKE2b compression is reused from this archive's v0.5 consensus-hash package, not new cryptographic design.

Verified on Blood 0.0.22 (#22a8a91f, store vintage #97d9c993):

    ok: 5 published hash vectors and generated fixture file agree
    ok: check
    ok listed=0 picked=29 executed=29 passed=29 failed=0 skipped=0 refused=0
    ok: 0 lint findings

Coverage includes sizes 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 16, 17, 31, 32 and 33; real zero and repeated leaves; reordered or tampered inputs; rejecting duplicate-last padding; malformed lengths; and preserving the input. The Rust crate was not executed in this verification. No claim is made about sequence commitments (which use a **different** branch domain/algorithm), native/WASM execution, throughput, consensus activation rules, or network acceptance.
