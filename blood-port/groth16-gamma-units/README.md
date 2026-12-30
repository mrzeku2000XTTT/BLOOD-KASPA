# Groth16 gamma script units

Pinned Rusty Kaspa v2.3.0 Groth16 gamma_abc_g1 script-unit charge in
`crypto/txscript/src/zk_precompiles/groth16/mod.rs`
`deserialize_verifying_key_with_metering` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

Each gamma element costs 250000 script units. An empty gamma count is
rejected before the product. A public-input count whose successor is not
the gamma count is rejected before the product. The product stops at the
u64 maximum.

Public inputs 0 and gamma count 0 is none. Public inputs 0 and gamma
count 1 is 250000. Public inputs 1 and gamma count 2 is 500000. Public
inputs 4 and gamma count 5 is 1250000. Public inputs 5 and gamma count 6
is 1500000. Public inputs 41 and gamma count 42 is 10500000. Public
inputs 0 and gamma count 5 is none. Public inputs 73786976294837 and
gamma count 73786976294838 is 18446744073709500000. Public inputs
73786976294838 and gamma count 73786976294839 is 18446744073709551615.
Public inputs 18446744073709551615 are none.

This does not deserialize a key, does not verify a proof, and does not parse a script.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```
