# Subnetwork ids

Pinned Rusty Kaspa v2.3.0 `SubnetworkId` in `consensus/core/src/subnets.rs`
at `2607c4629fe3eddad4e957247c6955358fc96e04`.

An id is 20 bytes. Native is 20 zero bytes. Coinbase is `0x01` followed
by 19 zero bytes. Registry is `0x02` followed by 19 zero bytes. Builtin
means coinbase or registry. Builtin-or-native is any of those three.
A first byte of `0x03` with 19 zero bytes matches none of them. A length
other than 20 matches none of them. A non-zero tail byte rejects the
otherwise matching id.

`subnetwork_from_byte` writes that byte and 19 zeros.
`subnetwork_from_namespace` requires 4 bytes, copies them, and writes 16
zeros. Four zero bytes produce the native id.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```
