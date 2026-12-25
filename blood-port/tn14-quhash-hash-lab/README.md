# TN14 QuHash fixed-domain native Blood hash primitives

Separate, prerelease Testnet 14 scope; never use these to reinterpret TN10's
MuHash commitments. Protocol reference: official Rusty Kaspa
`v2.3.0-tn14.1`, commit `e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff`.

## Interface

`kaspa.tn14_quhash_hash.hash384(domain, bytes)` returns 48 bytes using the
correct BLAKE2b digest size, sequential parameter block, no key, and an
explicit domain enum: Record, Page, Node, LinkFrame or Init. Each domain is
the exact public upstream personalization string (right-zero-padded to
16 bytes), **not** a key. An empty input still executes one final block;
exact multiples of 128 bytes use the existing last block as final. The
local message bound is 65,536 bytes, checked before hashing. This is a
one-shot primitive; an over-limit message is unsupported, not a protocol
invalidity verdict.

`kaspa.tn14_quhash_hash.cursor_hash(bytes)` is a separate fixed-domain
BLAKE2b-256 keyed hash, accepting only the 120-byte cursor preimage. The
public key is the literal `QuHashRoot`. It is not BLAKE2b-384 nor a truncation
of the internal digest. It rejects other widths; it does not establish
cursor invariants, endpoints, chain authority, or state availability.

Both functions are pure implementation in Blood, not wrappers around
Rust, Python, SDKs or system cryptography. The 12-round compression, IV,
sigma schedule, little-endian words and modular u64 operations are reused
from the repository's existing `core-workspace/txcodec/blake2.blood`:
SHA256 `8410602c9f3401d1b5bdbb05fd92177b46df2374a781cfd78518da1bec1c81ee`.
The offline harness asserts that exact source fragment (except one
updated counter-bound comment) remains in the new implementation.
No existing package changes; the primitive exposes no arbitrary key
material. Not audited cryptography and no claim of constant time.

## Evidence

The verifier compares independently computed Python hashlib outputs for
all five personalization domains across empty and exact compression
boundaries, large page sizes and the local record limit. It verifies
the actual published upstream literals for record digest, initial
endpoint, initial/empty commitment, frame roots with 1/64/65/129/257
events, 129-event frame link, split/partial/drained cursor commitments.

The test-only pipeline imports the sibling `tn14-quhash-lab` actual
event/page/link/cursor preimage APIs rather than duplicating production
byte framing. Its local bottom-up frame-vector assembly is test
scaffolding; queue, retention, history, snapshots, IBD and authority are
not implemented by this package. A separate composition package can
consume these primitives without importing Python, Rust or these tests.

To reproduce, supply local copies of the three immutable upstream source
files; the harness enforces their exact SHA-256. No web requests occur.
Use Blood 0.0.22 and Clang for the native backend.

| Official path | Local filename | SHA-256 |
|---|---|---|
| crypto/quhash/src/lib.rs | quhash.rs | ef04fe926ea15f40194b46517a946ba0df110c94eae3241781c43dac9f436ca7 |
| crypto/quhash/src/tests.rs | quhash-tests.rs | 6f163c636a8d887748301ade835a8e4912adba346606ae535613976f902e972c |
| crypto/hashes/src/hashers.rs | hashers.rs | b3124b9b25dde0af11f4fa989e10a0abc2b06ea25571e3564de24cbca0deb6ce |

    python3 -B verify.py --sources /path/to/pinned-sources --native

The harness stages the two Blood packages in a private temporary
workspace. This does not sync a node or touch external peers, funds, keys,
mining, Testnet 10 state or mainnet.
