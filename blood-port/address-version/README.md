# Address version

Pinned Rusty Kaspa v2.3.0 `Version` in `crypto/addresses/src/lib.rs`
at `2607c4629fe3eddad4e957247c6955358fc96e04`.

The three production names are exact and case-sensitive. `PubKey` is byte 0
and the payload length is 32. `PubKeyECDSA` is byte 1 and the payload length
is 33. `ScriptHash` is byte 8 and the payload length is 32.

`pubkey`, `PUBKEY`, and `PubKeyEcdsa` are none. Bytes 2, 7, 9, and 255 are
none. Kind 4 is none. An empty name is none.

`address_version_from_u8` returns the same byte when it is one of those three.
`address_version_from_name` returns the byte. `address_version_name` returns
the same bytes. `address_version_payload_len` returns 32 or 33.

This does not decode an address payload and it is not bech32.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```
