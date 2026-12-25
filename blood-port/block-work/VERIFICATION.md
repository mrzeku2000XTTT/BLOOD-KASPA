# Verification receipt (offline block work package)

Compiler: Blood 0.0.22 (#22a8a91f, store vintage #97d9c993), verified local
binary SHA-256 `00ef5d447d5caaf6ee633e00cf645aeb4904c7fd9f0e381145721d99067bfc88`.

Native run used Debian clang 19.1.7 (3+b1), x86_64-pc-linux-gnu. The local
prepared native toolchain had LLVM 19's bin directory prepended to PATH and
its LLVM + architecture-specific library directories prepended to
LD_LIBRARY_PATH; BLOOD_CC pointed to clang-19. No installs/downloads.

All these commands executed with BLOOD_TOOLCHAIN_AUTO=0, BLOOD_OFFLINE=1,
BLOOD_NO_VERDICT_CACHE=1:

```
$ python generate.py --check
fixture check passed
$ blood check
ok: check
$ blood lint
ok: 0 lint findings
$ blood test --engine vm
ok listed=0 picked=86 executed=86 passed=86 failed=0 skipped=0 refused=0
$ blood test --engine native
ok listed=0 picked=86 executed=86 passed=86 failed=0 skipped=0 refused=0
```

86 named tests cover 590 public assertions:
- 7 genesis/archived TN10 compact words, 19 named compact boundary cases.
- 16 named raw target cases and 5 wrong-width inputs.
- 435 compact sweep vectors (every exponent 0..34 crossed with 11 mantissas,
  plus 50 deterministic seeded additional compact values).
- 51 deterministic random-width target vectors; 57 level cases.

In a separate temporary package, independently included the existing v0.6
`difficulty/target.blood`, and compared exact compact-created work against the
raw-target work for all 256 exponent bytes crossed with 11 boundary
mantissas (2,816 pairs). Both engines passed the generated comparison test:

```
$ blood check
ok: check
$ blood test --engine vm
ok listed=0 picked=1 executed=1 passed=1 failed=0 skipped=0 refused=0
$ blood test --engine native
ok listed=0 picked=1 executed=1 passed=1 failed=0 skipped=0 refused=0
```

No compiled Rust node/reference, PoW checking, network acceptance, wallet
signing, DAA calculations, cumulative work, or performance guarantees are
claimed. Only the defined numerical scope is verified.
