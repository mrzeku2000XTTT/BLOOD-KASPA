# Transaction fee

Pinned Rusty Kaspa v2.3.0 populated transaction fee in
`consensus/src/processes/transaction_validator/tx_validation_in_utxo_context.rs`
at `2607c4629fe3eddad4e957247c6955358fc96e04`.

The fee is the input amount total minus the output value total. Inputs 100
and outputs 40 leave 60. Inputs 100 and 50 against outputs 30 and 20 leave
100. Equal amounts leave 0.

The input total may reach 2900000000000000000. One sompi above that is none.
That full input against one sompi leaves 2899999999999999999.
An output total above the input total is none. Output 41 against input 40 is
none.

This subtracts two totals. It does not check a script.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```
