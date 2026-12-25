# Shared Blood core workspace prototype

Four local packages, pinned compiler 0.0.22, all `caps: []`. This is a workspace-native integration of original v0.6 address, TX codec/hash, contextual mass and dynamic unsigned builder. The original labs remain in the v0.6 archive. Test cases are identical/reused, not extra coverage.

Run using checksum-verified compiler, with auto fetch and verdict cache disabled:
```sh
export BLOOD_TOOLCHAIN_AUTO=0 BLOOD_OFFLINE=1 BLOOD_NO_VERDICT_CACHE=1
blood check
blood test --engine vm
blood lint
```
Observed on Linux VM: 186/186 passed, check OK, lint 0. No native or Windows build, network connection or signing. All source modules are experimental and intended for public/synthetic data only. The original upstream reference and ISC license stay with the v0.6 archive.

Two additional overflow-saturation tests were added after the 186-case full run and passed as a targeted two-case run, check and lint. Full 188-case rerun pending.

Update: full 188/188 cache-bypassed VM run passed, then after recovering isolated checksum-verified Debian Clang/LLD 19.1.7 all 188/188 native Linux test cases compiled and executed successfully. No fresh coverage of Windows or real network.
