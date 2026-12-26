# R0 seal length

Pinned Rusty Kaspa v2.3.0 seal byte-length gate in
`crypto/txscript/src/zk_precompiles/risc0/mod.rs`
`parse_seal` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

The byte length must be a multiple of 4. An empty seal has length 0 and
is accepted. A remainder is rejected. Length 0 returns 0. Length 4
returns 0. Length 8 returns 0. Length 1 returns 1. Length 2 returns 1.
Length 3 returns 1. Length 5 returns 1. Length 18446744073709551612
returns 0. Length 18446744073709551615 returns 1.

This does not read the four-byte words and does not verify a proof.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```
