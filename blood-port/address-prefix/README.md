# Address prefix

Pinned Rusty Kaspa v2.3.0 `Prefix` in `crypto/addresses/src/lib.rs`
at `2607c4629fe3eddad4e957247c6955358fc96e04`.

The four production names are exact and case-sensitive. `kaspa` is kind 0.
`kaspatest` is kind 1. `kaspasim` is kind 2. `kaspadev` is kind 3.

`Kaspa`, `KASPA`, `kaspa-mainnet`, `a`, and `b` are none. Kind 4 is none.
An empty name is none. A shorter or longer byte string is none.

`address_prefix_from_name` returns the kind. `address_prefix_name` returns
the same bytes. Kind 5 and kind 255 are none.

This does not decode a payload and it is not bech32.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```
