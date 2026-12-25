# Verification

Pinned public archive SHA-256:
b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970.

Independent Python generate.py --check implements top-down SMT reference,
not the Blood common-prefix skipping algorithm. Reads original gzip and prior
independent accepted source receipts, not Blood output. 320 original sequence
commits matched header fields. All 320 actual contexts, shortcut block ids
and sequence hashes, and first 221 earlier reviewed payload/lanes roots
matched. Eight synthetic multi-lane fork/expiry transitions and five raw SMT
roots include final-bit divergence, reversed seven-leaf canonical ordering,
empty and singleton roots. Synthetic math only, not original archive blocks.

- Blood check: PASS
- VM: 4/4
- Native dev: 5/5
- Native release: 5/5
- Blood lint: 0 findings

Native test verifies all 320 actual receipts in order by actual selected-parent
branch. Branch-dependent roots at 216/217/218 and 219/220 explicitly checked.
Native computes all lane states, not caller-supplied expected state.
VM checks original first archived commit, generic sparse roots, fork/expiry
and malformed order/rules.

Source SHA256 f482f551c8294fa10b234dfba0ac15087f5ac7b1460e5ea90829f83ce6ca9409.
Fixture manifest SHA256
00098a7128378469efa6fdc2de6dc2c068f30817fd34e3c3d33bea8cb3bb70dd.

Actual row320 sequence:
3e49d1335e17301a0e36d3400a1818b18920f9664f0fe11950a0d7381094067d.
Actual row320 active lanes root:
64a900cb14b214846112804cfbd9b79b27e34cbe5cb3c9c2e6d2598c94a8f5d4.
