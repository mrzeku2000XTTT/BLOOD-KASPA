# Minimal script-number bytes

Pinned Rusty Kaspa v2.3.0 `serialize_i64` with `size = None`, the path
`OpcodeData<i64>` uses, in `crypto/txscript/src/data_stack.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`. An encoding longer than 8
bytes is rejected.

`script_num_minimal` takes the absolute value and emits little-endian
bytes while the magnitude is nonzero. If the last emitted byte has its
high bit set, one 0 byte is appended. A negative value then sets the
high bit of the final last byte. Zero is an empty vector. The i64
minimum, -9223372036854775808, encodes to 9 bytes and is none.

Pins: 0 is empty; 1 is `01`; -1 is `81`; 16 is `10`; 127 is `7f`; 128
is `8000`; -127 is `ff`; -128 is `8080`; 255 is `ff00`; 256 is `0001`.
The byte encoding of -1 is the single byte 129. The opcode for -1 is
79 and is not emitted.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```
