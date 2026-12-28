# Standard script payload

Pinned Rusty Kaspa v2.3.0 payload bytes inside
`extract_script_pub_key_address` in
`crypto/txscript/src/standard.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

`standard_script_payload` returns the standard script payload. It does not build an address.
It does not hash the script. Version other than 0
is none. A pubkey script is length 34, byte 0 is `0x20`, and byte 33 is
`0xac`. The payload is the 32 bytes at indexes 1 through 32. An ECDSA
pubkey script is length 35, byte 0 is `0x21`, and byte 34 is `0xab`. The
payload is the 33 bytes at indexes 1 through 33. A script-hash script is
length 35, byte 0 is `0xaa`, byte 1 is `0x20`, and byte 34 is `0x87`. The
payload is the 32 bytes at indexes 2 through 33. Any other shape is none.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Pins

| Version | Script | Result |
| --- | --- | --- |
| 0 | `0x20`, 32 bytes of `0x11`, `0xac` | those 32 bytes |
| 0 | `0x21`, 33 bytes of `0x22`, `0xab` | those 33 bytes |
| 0 | `0xaa`, `0x20`, 32 bytes of `0x33`, `0x87` | those 32 bytes |
| 1 | otherwise valid pubkey script | none |
| 0 | empty | none |
| 0 | pubkey script with the last byte changed | none |

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```
