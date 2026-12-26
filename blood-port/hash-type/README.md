# Hash type byte

Pinned Rusty Kaspa v2.3.0 `SigHashType` in
`consensus/core/src/hashing/sighash_type.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

`hash_type_from_u8` accepts only `0x01`, `0x02`, `0x04`, `0x81`, `0x82`,
and `0x84`. Every other byte is none, including `0x00`, `0x03`, `0x80`,
and `0x09`.

The predicates use mask `0x07` for the low bits and bit `0x80` for the
high flag. They do not consult the allow list, so `0x09` is all and
`0x80` has the high flag even though `hash_type_from_u8` rejects both.
`0x81` is both all and the high flag.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```
