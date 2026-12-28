# Script public key hex

Pinned Rusty Kaspa v2.3.0 `ScriptPublicKey` human-readable text in
`consensus/core/src/tx/script_public_key.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

`script_public_key_to_hex` writes the version as exactly four lowercase hex
characters, then the script as lowercase hex. `script_public_key_from_hex`
returns none when the text length is below 4, when the length is odd, or when
a character is outside `0-9`, `a-f`, and `A-F`. On success the returned bytes
are the two big-endian version bytes followed by the script.

`0000` decodes to two zero bytes. `00`, `000`, and `00000` are none. Version 0
and an empty script encode as `0000`. Version 1 encodes as `0001`. Version 256
encodes as `0100`. Version 49374 and script bytes 0 through 34 inclusive encode
as `c0de000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f202122`.
Uppercase `C0DE` with an empty script decodes to version bytes `c0 de`.

This does not build an address and it does not implement the Borsh byte layout.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```
