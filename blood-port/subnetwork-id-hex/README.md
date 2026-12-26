# Subnetwork id hex

Pinned Rusty Kaspa v2.3.0 `SubnetworkId` hex in `consensus/core/src/subnets.rs`
at `2607c4629fe3eddad4e957247c6955358fc96e04`.

`subnetwork_id_to_hex` accepts 20 bytes and writes 40 lowercase hex characters.
`subnetwork_id_from_hex` accepts exactly 40 hex characters. It accepts either
case. Any other length is none. A character outside `0-9`, `a-f`, and `A-F`
is none.

Twenty zero bytes encode as forty `0` characters. The coinbase id starts with
`01`. The registry id starts with `02`. Byte `0xab` encodes as `ab`.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```
