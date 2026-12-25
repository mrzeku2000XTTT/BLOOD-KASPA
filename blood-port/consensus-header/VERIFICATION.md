# Verification receipt (2026-12-24)

- Official pinned Rusty Kaspa v2.3.0 commit 2607c4629fe3eddad4e957247c6955358fc96e04.
- Blood compiler v0.0.22 VM: `blood test --engine vm` picked/executed 11, passed 11, failed 0, refused 0; `blood check` and `blood lint` pass without findings. Repeated these checks in the integrated local fork module.
- Regenerated fixture bytes from pinned upstream using independent CPython struct and keyed BLAKE2b-256: four published genesis hashes reproduced; seven positive byte fixtures and four malformed input fixtures. Blood emitted byte-exact preimages for all seven valid fixtures and rejected malformed representations.
- This module implements header hash *preimage serialization*, not the BLAKE2b digest, PoW, consensus validation, networking or signing. No transactions, node connections or funds were used.
