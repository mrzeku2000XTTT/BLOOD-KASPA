# Verification receipt
- Compiler: official Blood 0.0.22 (#22a8a91f, store vintage #97d9c993), existing verified temporary isolated toolchain.
- Executed `blood test --engine vm`: `ok listed=0 picked=17 executed=17 passed=17 failed=0 skipped=0 refused=0`, exit 0.
- Executed `blood check`: `ok: check`, exit 0.
- Executed `blood lint`: `ok: 0 lint findings`, exit 0.
- All 7 composed header digests and 10 exact stream/block-boundary digest vectors matched the independently generated expected bytes. Four official public genesis hash constants independently anchored the oracle; TN10 genesis f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370.
- No external network, miner, keys, signing, broadcast, native library, FFI, or Rust runtime used or claimed. Only Blood VM tests verified.
