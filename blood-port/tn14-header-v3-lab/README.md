# TN14 normal v3 header: wire to canonical ID receipt

On the [pinned Testnet 14 prerelease](https://github.com/kaspanet/rusty-kaspa/tree/e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff),
the **value** carried in the 32-byte UTXO commitment slot is a QuHash
commitment. The normal header version is 3. There is not an extra QuHash
field in the wire format, and the header ID still uses the distinct
`BlockHash` domain. The header alone cannot identify the network or
tell you how a 32-byte value was produced.

`inspect` therefore requires an independently opened, sealed
`kaspa.tn14_profile.Identity`, a raw BlockHeader **payload** (not a complete
P2P frame), and separately supplied expected ID and commitment. It uses
the existing Blood peer-header decoder to expand parent runs, produce the
canonical preimage and compute the ID, then checks v3, nonempty direct
parents, and both pins. A successful receipt only proves that these bytes
match the supplied inputs. It does not recompute the UTXO set, validate
the parent chain, authenticate state, verify PoW or admit a block.

## Independently reproduced evidence

The first five **synthetic** normal headers adapt upstream's non-genesis
`test_header_hashing` fixture to version 3 and use the five published
QuHash test commitments (empty, full, split, partial, drained). Further
cases exercise repeated parent levels, padded 192-bit blue work, fixed-field
byte order, and maximal representable scalars. These are **not captured TN14
blocks**. The local 4 KiB input restriction and the existing strict protobuf
decoder intentionally accept a subset of the protocol.

The oracle pins seven source SHA-256 digests. It compiles the original Rust
[canonical header serialization](https://github.com/kaspanet/rusty-kaspa/blob/e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff/consensus/core/src/hashing/header.rs)
and actual length/blue-work helpers against a recording hasher to capture
exact preimages; the Rust stand-ins receive the fixture's expanded parents.
Python separately constructs those bytes and independently computes the
32-byte keyed BLAKE2b header IDs. Official protobuf schemas generate the
compressed-parent wire inputs using protoc. Both Blood backends must return
the exact reference preimage and ID. Rejections cover wrong version,
genesis-shaped/no direct parents, stale ID after changing the supplied
root, root mismatch, malformed widths/runs/work, and missing/truncated or
oversized input.

Run on Linux with Python 3.10+, Blood 0.0.22, native Clang 19, rustc and
protoc. The sibling TN14 profile module is a required source dependency;
the test uses its real Identity constructor. No network or key access.

    python3 blood-port/tn14-header-v3-lab/test.py PATH/TO/PINNED/RUSTY-KASPA
