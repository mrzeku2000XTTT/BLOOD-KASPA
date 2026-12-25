# Verification receipt

Reference: Rusty Kaspa v2.3.0 (2607c4629fe3eddad4e957247c6955358fc96e04), local Rust 1.95.0. `reference.py` checks four pinned source hashes before compiling the exact selected method bodies with a recording writer. Replaying the emitted fixture corpus reproduced the checked-in tests. Tested on Linux x86_64, Blood 0.0.22 (#22a8a91f).

- 12 byte-exact range pairs; 48 normal/batched keys with full round-trip checks; 144 inclusive/exclusive range decisions; four malformed-input test groups.
- Blood VM actual: `ok listed=0 picked=64 executed=64 passed=64 failed=0 skipped=0 refused=0`
- Blood check: `ok: check`. Blood lint: `ok: 0 lint findings`.
- Computed hashes: Rust oracle TSV `27f7275ac901c4fe713756b6acc04827d826220b7a6019d4b5411d5af25fdadb`, generated Blood tests `2116fc4b502286d8bb0682b46bedf783ba2886d9d8eead1e7dfdaa98224287ac`, Blood implementation `967e84ad7808c05affc48d7b8eddfb05249d4d0f36a6f971720554d951991ba0`.
- No database, RocksDB integration, disk mutation API, live node, or network credentials used. The reference uses standalone physical-layout adapters described in README.
- Blood native actual (verified isolated Debian Clang 19.1.7): `ok listed=0 picked=64 executed=64 passed=64 failed=0 skipped=0 refused=0`.
