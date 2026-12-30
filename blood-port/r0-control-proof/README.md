# R0 control proof length

`r0_control_proof_status` checks a caller-supplied hash function id and digest count.

Hash function ids 0, 1, and 2 are recognized. Only id 1 is accepted. Id 0 with digest count 9 returns 2. Id 2 with digest count 0 returns 2. Id 3 returns 1. Id 1 with digest count 0 returns 0. Id 1 with digest count 8 returns 0. Id 1 with digest count 9 returns 3.

This reports one length check. It does not verify a proof.

This is not a script engine and not a signer.

`current_adoption_allowed` and `live_sync_enabled` stay false.

```
python verify.py
python verify.py --engine vm
python verify.py --engine native
```
