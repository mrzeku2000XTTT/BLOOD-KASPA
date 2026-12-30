# Transaction version commit

Pinned Rusty Kaspa v2.3.0 `ComputeCommit` version selection in
`consensus/core/src/tx.rs` at `2607c4629fe3eddad4e957247c6955358fc96e04`.

Version 0 selects the count tag. Every version greater than or equal to 1
selects the budget tag. `transaction_version_expects_count` is the opposite of
`transaction_version_expects_budget`. `transaction_version_commit_tag` is 0
when the count predicate is true and 1 when the budget predicate is true.

Version 0 returns true, false, and tag 0. Version 1 returns false, true, and
tag 1. Version 65535 returns false, true, and tag 1.

This does not encode an input and it does not choose a byte length.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```
