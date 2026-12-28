# Canonical data push

Pinned Rusty Kaspa v2.3.0 `ScriptBuilder::add_raw_data` in
`crypto/txscript/src/script_builder.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

`canonical_data_push` encodes one payload with the canonical push
opcode and no script-size limit and no element-size limit. Empty data
is the single byte `00`. The single byte `81` is the single byte `4f`.
A single byte from 1 through 16 is `50` plus that value, so `01` is
`51` and `10` is `60`. Every other single byte, including `00`, `11`,
`80`, and `ff`, is `01` followed by that byte. The byte `00` is not the empty push.

A payload of length 2 through 75 starts with an opcode equal to that
length, then the payload bytes. Length 76 through 255 starts with
`4c`, then one length byte, then the payload. Length 256 through 65535
starts with `4d`, then the length as a little-endian u16, then the
payload. A longer payload starts with `4e`, then the length as a
little-endian u32, then the payload. Long payloads are not rejected.

Pins: empty is `00`; `81` is `4f`; `01` is `51`; `10` is `60`; `00` is
`0100`; `11` is `0111`; `80` is `0180`; two zero bytes are `020000`;
75 bytes of `2a` start with `4b`; 76 bytes of `2a` start with `4c4c`;
256 bytes of `2a` start with `4d0001`.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```
