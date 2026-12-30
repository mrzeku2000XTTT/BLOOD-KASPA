# R0 merkle index

`r0_merkle_index` reads four bytes, low byte first. Bytes 0, 0, 0, 0 are 0. Bytes 1, 0, 0, 0 are 1. Bytes 0, 1, 0, 0 are 256. Bytes 255, 255, 255, 255 are 4294967295. One byte, three bytes, and five bytes are none.

This reports one index. It does not verify a proof.

This is not a script engine and not a signer.

`current_adoption_allowed` and `live_sync_enabled` stay false.

```
python verify.py
python verify.py --engine vm
python verify.py --engine native
```
