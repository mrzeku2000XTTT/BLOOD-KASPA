# Explicit push-data encoding

Pinned Rusty Kaspa v2.3.0 `ScriptBuilder::add_raw_data_with_data_opcode` in
`crypto/txscript/src/script_builder.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

`explicit_data_push` returns the explicit push-data bytes for a payload.
The prefix is chosen only by length. It does not canonicalize a single
byte into Op1Negate or Op1 through Op16. It does not apply the 1000000
script budget.

Empty data is `00`. Payload `01` is `01 01`, not opcode `51`. Payload
`00` is `01 00`. Payload `02` is `01 02`. Payload `10` is `01 10`, not
opcode `60`. Payload `51` is `01 51`. Payload `81` is `01 81`, not
opcode `4f`.

Length 1 through 75 is the length byte, then the payload. Length 76
through 255 is `4c`, the length byte, then the payload. 76 bytes of
`22` start with `4c 4c`. 255 bytes of `33` start with `4c ff`. Length
256 through 65535 is `4d` and a little-endian u16. 256 bytes of `44`
start with `4d 00 01`. 65535 bytes start with `4d ff ff`. Length 65536
through 4294967295 is `4e` and a little-endian u32. 65536 bytes start
with `4e 00 00 01 00`.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Pins

| Payload | Encoding |
| --- | --- |
| empty | `00` |
| `00` | `01 00` |
| `01` | `01 01` |
| `02` | `01 02` |
| `10` | `01 10` |
| `51` | `01 51` |
| `81` | `01 81` |
| 76 bytes of `22` | `4c 4c` then the payload |
| 255 bytes of `33` | `4c ff` then the payload |
| 256 bytes of `44` | `4d 00 01` then the payload |
| 65535 bytes | `4d ff ff` then the payload |
| 65536 bytes | `4e 00 00 01 00` then the payload |

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```
