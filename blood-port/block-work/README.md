# Public block work arithmetic (Blood 0.0.22)

Pure Blood, with capability-free standard BigInt arithmetic. This is an offline
numerical primitive, **not** mining, validation of a proof, full difficulty
adjustment, cumulative chain work, or block/DAG acceptance.

## Interfaces and bounds

* `calc_work_be(bits: u32) -> Option<Vec<u8>>`: exactly 24-byte unsigned
  big-endian `Uint192` work. Mirrors decoding and work from the pinned Rust
  source on the defined representable domain. The exponent is explicitly
  limited to 0..34 as in v0.6's difficulty package. Small exponents are shifted
  right before checking the sign. The 256-bit target truncation at exponents
  33–34 is intentionally preserved. Negative decoded mantissa, zero target,
  and work not representable in 192 bits return None. Exponents >=35 return
  None deliberately (upstream shifts of 256 bits or more are debug/release
  dependent). These errors do not imply protocol block rejection by themselves.
* `calc_target_work_be(target: Vec<u8>) -> Option<Vec<u8>>`: exactly 32
  big-endian input bytes, output as above. Reject 0 (overflow), all 0xff
  (the fixed-width upstream divisor `target+1` cannot be represented), and any
  target whose exact result exceeds 192 bits. Max-target rejection matters for
  raw input even though that magnitude isn't compact-decodable. A short or
  long magnitude is not silently padded/truncated. In particular, the
  `target=2^64-1` quotient is `2^192` and does not fit; `target=2^64` fits.
* `level_work_be(level: u8, max_block_level: u8) -> Vec<u8>`: exact 24-byte
  big-endian result with zero at level 0 and exponent capped at pinned
  `MAX_WORK_LEVEL=128`. This mirrors the primitive even for unusual u8 values.
  The caller decides whether the levels are meaningful under its own rules.

Public integer semantics: use the widened numerator `2^256`, which takes 257
bits, and integer division by `target+1`. On the nonzero nonmax domain this
equals Rust's `(!target / (target+1)) + 1` exactly. The wider intermediate is
deliberate; narrowing is checked before byte conversion. There is no float,
no unbounded parse of untrusted input (raw width is checked first), no secret
material, no native FFI dependency. The largest intermediate numerator is
257 bits. Existing v0.6 compact codec is independent and is not imported by
default: Blood requires local path dependencies to be members of a shared
workspace. This package adds no edits to existing packages or workspace but
includes the optional cross-check against that codec.

Reference (archive pin 2.3.0; upstream commit
`2607c4629fe3eddad4e957247c6955358fc96e04`):
[calc_work and level_work](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/difficulty.rs),
[compact conversion](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/math/src/lib.rs),
[fixed-width shift/add](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/math/src/uint.rs),
[BlueWorkType and MAX_WORK_LEVEL](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/lib.rs).

## Reproduce

The generated suite uses a separate Python integer oracle evaluating the
upstream 256-bit complement identity; its decoder uses integer
multiplication/modulo instead of the Blood BigInt bitwise/masked shift path.
No Python used at runtime.

```sh
python3 generate.py --check
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
blood check
blood lint
blood test --engine vm
blood test --engine native
```

Native execution needs a supported native compiler and toolchain such as
clang 19.1.7 in the verified run recorded in VERIFICATION.md.
For a separate cross-check on the independently developed v0.6 compact codec,
copy both the implementation and test into a temporary package (from here):

```sh
p=$(mktemp -d)
cp work.blood package.blood "$p"/
cp ../difficulty/target.blood "$p"/compact.blood
cp cross_check.blood.txt "$p"/cross_test.blood
(cd "$p" && blood check && blood test --engine vm && blood test --engine native)
```

A compiled Rust differential test remains an important future gate. The finite
local fixtures do not establish that historical or future blocks are valid or
that a network node can safely use this result for consensus.
