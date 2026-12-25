# Verification (2026-12-24)

Blood v0.0.22 (#22a8a91f), verified compiler supplied by parent.
- `blood test --engine vm`: ok listed=0 picked=85 executed=85 passed=85 failed=0 skipped=0 refused=0.
- `blood check`: ok: check
- `blood lint`: ok: 0 lint findings.
- 32 prior preimage and rejection tests; 23 pure Blood BLAKE2b full hash/ID comparisons; 30 pure Blood BLAKE3 tests (5 official Kaspa v1 ID vectors, 14 official BLAKE3 keyed vectors, 10 independent public Kaspa domain vectors, one rejection).
- Exact upstream static Kaspa expectations: 14/14 full transaction hashes; 14/14 transaction IDs (9 v0, 5 v1). 
- BLAKE3 published keyed lengths: 0, 1, 63, 64, 65, 1023, 1024, 1025, 2048, 2049, 3073, 4096, 4097, 8193 bytes. All checked against published expected digests and independent Python blake3 1.0.8 oracle. Also checked public Kaspa PayloadDigest/TransactionRest domain vectors on 0, 64, 1025, 3073 and 4097 bytes each, generated with that separate implementation.
- Official BLAKE3 1.8.2 test vector JSON SHA256 dcb91ea8accc77e6d6e632af7cdc1a99a9f3ae78cf648da595c7d064db32f624, source https://raw.githubusercontent.com/BLAKE3-team/BLAKE3/1.8.2/test_vectors/test_vectors.json
- Independent oracle wheel blake3-1.0.8-cp312-cp312-manylinux_2_17_x86_64.manylinux2014_x86_64.whl SHA256 504d1399b7fb91dfe5c25722d2807990493185faa1917456455480c36867adb5 (matched official PyPI release JSON). Installed and used only in isolated temporary environment, not shipped in package. Python hashlib BLAKE2b independently reproduces v0 and full hashes.
- Test input is only public synthetic data. Hash domain separators are fixed PUBLIC protocol constants, not secret keys. All tests were offline. No network, wallet, secrets, real UTXOs, signing, spending, consensus validation, node run or native executable test took place. Oracle dependency fetch was for independent testing only.
