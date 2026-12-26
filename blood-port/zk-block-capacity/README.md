# Zk tag block capacity

Pinned Rusty Kaspa v2.3.0 zk tag block capacity in
`crypto/txscript/src/zk_precompiles/tags.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

Tag 0x20 costs 140000 grams. Every other tag, including 0x21 and unknown
tags, costs 250000 grams. Capacity is the caller compute limit divided by
that gram cost, truncating.

Tag 0x20 and limit 500000 is 3. Tag 0x21 and limit 500000 is 2. Tag 0 and
limit 500000 is 2. Tag 0x20 and limit 0 is 0. Tag 0x20 and limit 139999 is
0. Tag 0x20 and limit 140000 is 1. Tag 0x20 and limit 280000 is 2. Tag
0x21 and limit 250000 is 1.

This does not parse a script and does not price script units.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```
