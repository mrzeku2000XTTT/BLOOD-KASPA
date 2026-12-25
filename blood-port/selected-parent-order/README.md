# Blood Kaspa selected-parent ordering lab

An experimental, offline, source-only Blood 0.0.22 module. Implements the exact Kaspa Rust v2.3.0 comparator of valid `SortableBlock` records: first unsigned BlueWorkType (Uint192), then the raw 32 byte hash lexicographically. Not a GHOSTDAG engine, node, network, validator, wallet, or mining implementation.

API:
- `compare(aw, ah, bw, bh)`: 24-byte little-endian numeric work and 32-byte hash (canonical raw/display order, never byte reversed); returns Some(-1/0/1) or None for wrong lengths.
- `select_parent(parents)`: max comparator index, returning the last equal index just as Rust Iterator::max. Empty or malformed records return None; conflicting work values for the same hash return None as a defensive boundary policy. Official store supplies consistent work for unique hashes; caller must still validate membership, work, ancestry, network and limits. The helper checks conflicts in O(n²), not intended for unlimited hostile inputs.

Reference: Rusty Kaspa tag v2.3.0, commit 2607c4629fe3eddad4e957247c6955358fc96e04. The local checkout has later port commits, but all five source files below and consensus/core/src/lib.rs were verified identical to the tag with git diff.
- [Ordering](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/src/processes/ghostdag/ordering.rs): compares blue work then hash.
- [Selected-parent](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/src/processes/ghostdag/protocol.rs): maximum sortable block.
- [BlueWorkType](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/core/src/lib.rs) and [Uint ordering](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/math/src/uint.rs): UInt192 is three little-endian u64 words, compared from high to low (equivalent to reverse byte comparison).
- [Hash](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/crypto/hashes/src/lib.rs): derives Ord over [u8;32]; From<u64> places word at byte offset 24 little-endian. Never treat as LE integer.
- [Official merge ordering test](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/src/model/stores/ghostdag.rs): expected ascending excluding selected parent [4,2,5,3,6]; 3 and 6 share blue work 11. Exact fixture transcribed to test adjacent comparators and maximum of those candidates.

Run from source directory with the pinned compiler:
```
blood test --engine vm
blood check
blood lint
```
Optional `python tools/generate_vectors.py` regenerates the fixture file and Blood tests deterministically using independent Python integer and bytes tuple ordering; not the Blood algorithm.

## Verification (2026-12-24)
- Compiler Blood 0.0.22 (#22a8a91f, std store #97d9c993); previously checksum-verified official archive.
- VM: 51/51 tests executed and passed (5 manual tests, 46 independent Python oracle test cases, each oracle verifies both comparison directions).
- Compiler check passed; lint zero findings.
- Actual fixtures include 64/128/192-bit boundary transitions, maximum, equality, raw hash ordering that would fail if endianness reversed, differing high/low limbs, malformed lengths, empty parent list and duplicate-inconsistent hash.
- The upstream fixture was read from actual reference source; no Rust execution (rustc unavailable). Python uses arbitrary precision numeric and byte-order builtin as independent oracle; this is a primitive-level differential check, not a compiled Rust parity test, no real block data or active network used.
- Tests ran in /tmp with isolated store; preserved package contains source and fixtures only. No generated caches, dependencies, private keys, network activity or fund operations.
