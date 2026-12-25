# TN14: composed, bounded QuHash frame hashing

Independent Blood frame arithmetic using the existing verified [canonical framing](../tn14-quhash-lab) and [personalized/keyed hash primitives](../tn14-quhash-hash-lab). No second event codec, byte serializer or BLAKE2 function. It executes those sibling implementations directly in Blood. It has no filesystem effects, network capability, wallet, UTXO state, or node-activation path.

This is a **bounded frame-hash witness**, not full QuHash or an authenticated consensus checkpoint. The local limit is 257 events (five pages), the largest published upstream test vector. Stable TN10 remains separate.

## API

- `frame_root(events)`: empty returns `.Ok(.None)`, matching the upstream choice to append no frame for an empty update. Too many events fail closed. Nonempty values use exact typed 49-byte events, canonical page preimages and the sibling's personalized BLAKE2b-384. Iterative reduction of page hashes uses the `QuHashNode` domain. Unpaired last pages/subtrees promote unchanged. This differs in control flow from the upstream top-down split, but computes the same tree for the tested shapes.
- `verify_frame(events, expected)`: first requires a 48-byte expected value, then recomputes the whole frame, refusing empty or differing roots. Output is an immutable opaque Frame containing its computed root and count. Matching an expected digest is not proof that the expected value was independently authenticated.
- `frame_link(before, frame)`: takes the exact typed frame, reuses its count and root for the canonical link preimage, and applies personalized BLAKE2b-384. No detached caller-specified count/root pair that could refer to different event sets. The preceding endpoint is still externally supplied; no retained sequence is authenticated.
- `initial_cursor()` computes the pinned initial endpoint; `cursor_commitment(fields)` checks the preceding package's necessary cursor shape rules and hashes the canonical 120-byte preimage with the sibling's separately keyed BLAKE2b-256. These functions do not validate full retained-frame counts, append/consume state, event validity or UTXO membership.

## Exact published prerelease vectors

Official Rusty Kaspa [v2.3.0-tn14.1](https://github.com/kaspanet/rusty-kaspa/tree/e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff), commit `e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff`.

Pinned files:
- [crypto/quhash/src/lib.rs](https://github.com/kaspanet/rusty-kaspa/blob/e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff/crypto/quhash/src/lib.rs), SHA-256 `ef04fe926ea15f40194b46517a946ba0df110c94eae3241781c43dac9f436ca7`
- [crypto/quhash/src/tests.rs](https://github.com/kaspanet/rusty-kaspa/blob/e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff/crypto/quhash/src/tests.rs), SHA-256 `6f163c636a8d887748301ade835a8e4912adba346606ae535613976f902e972c`
- [crypto/hashes/src/hashers.rs](https://github.com/kaspanet/rusty-kaspa/blob/e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff/crypto/hashes/src/hashers.rs), SHA-256 `b3124b9b25dde0af11f4fa989e10a0abc2b06ea25571e3564de24cbca0deb6ce`

The verifier regenerates Blood expectations using the **literal digest bytes from the pinned upstream tests**, with event inputs produced exactly as upstream: record hashes of single-byte index/2, each paired with create and spend of the all-zero test ID. The API returns the published frame roots at counts 1,64,65,129,257; the latter two cover both levels of uneven promotion. Exact published initial endpoint, empty cursor commitment, 129-event tail, full single-frame cursor, split 64+65-event two-frame cursor, partial cursor, and drained cursor commitments also match. A different local next ordinal reproduces the published partial commitment. A swapped-event or truncated prefix refuses the published expected frame, rather than producing evidence. Additional negatives reject empty and 258-event sealing attempts, wrong digest and endpoint widths, invalid cursor shape. External unrelated package attempted to mint a Frame literal and was refused by Blood's semantic privacy checker.

This is **published-vector parity**, not a newly executed full Rust crate; the two sibling packages independently establish compiled Rust byte-input parity and independent BLAKE2 digest parity. The composition test compares their actual joint Blood outputs with the literal upstream digest values, including nonempty trees. No dummy digest or test recorder is linked into this implementation. Fixture events are synthetic upstream test inputs, not accepted blocks/UTXO records.

## Reproduce

Use the same pinned Blood 0.0.22 and supported native clang/lld environment as the predecessor modules. Place the three exact local upstream source files above in one folder named `quhash.rs`, `quhash-tests.rs`, `hashers.rs`. From this directory:

```sh
python3 -B verify.py --sources /path/to/pinned-source-files --blood /path/to/blood
```

The program hashes all upstream files, regenerates and compares the literal vectors, pins both predecessor source hashes, builds a temporary workspace of unchanged sibling sources (workspace-level toolchain declaration only), checks and lints, then runs uncached VM/native and the external private-literal probe. No downloads or services.

## Remaining work

Port and independently verify actual queue append/consumption, ordered transaction spend matching, UTXO record hashing, retained frame proof reconstruction, authenticated state and snapshot import with complete range accounting. This composition caps frames for an offline proof lab; it is not a new protocol limit. None of these published arithmetic vectors establishes chain/UTXO authority or cryptographic security. TN14's prerelease parameters may change before activation.
