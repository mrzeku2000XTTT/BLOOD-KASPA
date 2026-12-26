# Archival compact-target difficulty ratio

Pure function for one supplied compact `bits` word. This is the pinned Rusty
Kaspa v2.3.0 converter `get_difficulty_ratio`:

`max_difficulty_target_f64 / Uint256::from_compact_target_bits(bits).as_f64()`

The numerator is `as_f64(2^255 - 1)`. Its IEEE-754 bits are
`5755600323779493888`, the same value as the source decimal
`5.78960446186581e76`. The compact encoding of that limit is `0x207fffff`
(545259519). Decoding it drops the low 29 `0xff` bytes, so the ratio at that
word is slightly above 1. The package does not replace the numerator with that
rounded target.

`kaspa.difficulty.decode_compact_be` performs the compact decode. This package
does not copy that codec. `uint256_be_as_f64` is the 256-bit `as_f64` conversion:
leading-zero align, top 53 bits, round-to-nearest-even, then `f64::from_bits`
with addition so a mantissa overflow bumps the exponent.

`current_adoption_allowed()` and `live_sync_enabled()` are false. There is no
RPC socket. This is not `GetBlockDagInfo`, not verbose `GetBlock` difficulty,
not a sampled DAA window, and not a proof-of-work check. The caller supplies
the compact word. Nothing here reads a virtual sink or a live header.

## Closed results

`difficulty_ratio` returns `None` when the compact codec returns `None`, or when
the decoded magnitude is zero. The zero case is a local guard: the reference
divides and produces `+infinity`. Exponents above 34 are the codec bound, because
the reference shift count can reach 256. A negative compact mantissa, checked
after the exponent-0..3 reduction, also decodes to zero and returns `None`.
`0x01800000` is not that case: the small-exponent shift clears its sign bit and
the value is 128.

## Reference

Rusty Kaspa commit `2607c4629fe3eddad4e957247c6955358fc96e04`, files
`math/src/uint.rs` (`as_f64`), `math/src/lib.rs` (`from_compact_target_bits`),
`consensus/core/src/config/constants.rs` (`MAX_DIFFICULTY_TARGET_AS_F64`), and
`rpc/service/src/converter/consensus.rs`. Rust is a test reference only.

Genesis and TN10 compact words are the public vectors already fixed in
`blood-port/difficulty`. They are inputs to the ratio, not current network state.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```

`verify.py` recomputes every expected bit pattern with Python integers and
IEEE-754 binary64, checks those literals are the ones in `tests.blood`, and
stages `blood-port/difficulty` beside this package. The staged workspace is
temporary. No network, archive capture, or machine-specific compiler path is
required for the Python check. The native engine needs the usual C toolchain
already used by this repository.
