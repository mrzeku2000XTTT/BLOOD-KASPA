# Redeem script hash

Pinned Rusty Kaspa v2.3.0 `pay_to_script_hash_script` in
`crypto/txscript/src/standard.rs` at
`2607c4629fe3eddad4e957247c6955358fc96e04`.

`redeem_to_script_hash_script` hashes the redeem script with unkeyed
BLAKE2b-256. The bytes are `0xaa`, then `0x20`, then the 32 digest
bytes, then `0x87`. The result length is 35. It does not take a precomputed digest.
It does not build an address.

This is not a script engine and not a signer.

`current_adoption_allowed()` and `live_sync_enabled()` stay false.

## Pins

| Redeem | Digest |
| --- | --- |
| empty | `0e5751c026e543b2e8ab2eb06099daa1d1e5df47778f7787faab45cdf12fe3a8` |
| byte `0x51` | `ce57216285125006ec18197bd8184221cefa559bb0798410d99a5bba5b07cd1d` |

Each script starts with `aa 20` and ends with `87`. The middle 32 bytes
are that digest. A 32-byte input is hashed again. It is not wrapped as
the digest.

## Run

From this directory, with Blood 0.0.22 on `PATH` or `BLOOD_EXE`:

```sh
python verify.py
python verify.py --engine vm
python verify.py --engine native
```
