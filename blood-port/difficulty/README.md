# Compact public target codec (Blood 0.0.22)

This pure offline package translates between the header's compact `bits` field
and a **32-byte, big-endian unsigned magnitude**. That explicit byte boundary
is not the surrounding header's wire layout. No side effects or capabilities.

* `decode_compact_be(bits: u32) -> Option<Vec<u8>>`: accepts exponents 0–34.
  `Some(32 zero bytes)` is a decoded value, **not** an acceptance decision.
  Follows the sign check *after* reducing exponents 0–3, and the Uint256 high
  byte truncation for exponents 33–34. Exponent 35 or higher always returns
  `None`; this is a deliberate package bound, not Kaspa block-rejection policy.
  At those exponents the reference can hit a shift count >=256 whose behavior
  depends on the build's debug assertions.
* `encode_compact_be(target: Vec<u8>) -> Option<u32>`: accepts exactly 32
  bytes, returns the canonical compact representation. It truncates discarded
  low bits instead of rounding and extends the exponent for a sign-set leading
  byte. Encoding is lossy: do not infer exact target equality from a round trip.

**Reference in this checkout:** `math/src/lib.rs`, `Uint256::from_compact_target_bits`
and `Uint256::compact_target_bits`; shift width/truncation in
`math/src/uint.rs` (`overflowing_shl`, `Shl<u32>`). Genesis input words come
from `consensus/core/src/config/genesis.rs`; TN10 words come from
`blood-port/live-header-fixtures` in the supplied archive, not live RPC.
Not a difficulty adjustment algorithm, proof-of-work verifier, target-range
validator, mining implementation, block acceptance check or node.

## Re-run offline

From this directory, with the pinned compiler in PATH:

```sh
python3 fixtures.py --check
blood check
blood lint
BLOOD_NO_VERDICT_CACHE=1 blood test --engine vm
```

51 named VM tests: check four genesis and three archived TN10 compact words,
normalization, sign cases, upper exponent behavior, invalid input widths, and
byte-for-byte independent expected targets. Fixtures use Python integer
arithmetic rather than the byte-index algorithm used by the Blood implementation.

Optional extended matrix (not checked in as generated Blood to keep source small):

```sh
work=$(mktemp -d)
cp ./*.blood "$work"/
python3 fixtures.py --sweep "$work/sweep.blood"
(cd "$work" && BLOOD_NO_VERDICT_CACHE=1 blood test --engine vm -k sweep)
```

Optional direct Rust reference comparison on a host with Cargo and the
dependencies cached (offline): `python3 fixtures.py --oracle-input | cargo run
--offline --manifest-path oracle/Cargo.toml`. The small reader invokes the
original `kaspa-math` methods, without copying their implementation. That
comparison has not been run in this checkout's initial tool environment:
no rustc or cargo was available. Passing the Blood matrix is not a substitute
for that second, compiled upstream run.

Measured here with Blood 0.0.22 VM, offline, verdict cache bypassed: 51/51
named tests; type check passed; lint reported zero findings. The extended
matrix also passed 117/117 VM batches, spanning 639 decode-plus-canonicalize
vectors and 765 independently supplied encode vectors (1,404 total).
