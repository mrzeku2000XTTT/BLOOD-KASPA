# Script-number decode

Pinned Rusty Kaspa v2.3.0 `deserialize_i64` in
`crypto/txscript/src/data_stack.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

`script_num_decode` returns none when the byte string is longer than 8
bytes. That is the only case where the Rust error name `NotMinimalData`
applies. An empty string is 0. Otherwise the high bit of the last byte
is the sign: clear is positive and set is negative. The other 7 bits of
that byte are the top magnitude bits. Preceding bytes fold from the end
toward the start as (accum shifted left 8) plus the next byte, then the
sign is applied. Encodings with extra zero high bytes are accepted.

Pins: empty is 0; `01` is 1; `81` is -1; `10` is 16; `7f` is 127;
`8000` is 128; `ff` is -127; `8080` is -128; `ff00` is 255; `0001` is
256; `8100` is 129; `0100` is 1; `0080` is 0. Nine zero bytes is none.

This is not a script engine, not a signer, and not an encoder.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```
