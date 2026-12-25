# Offline verification receipt

Compiler: Blood 0.0.22 (#22a8a91f; store vintage #97d9c993);
binary SHA-256 `00ef5d447d5caaf6ee633e00cf645aeb4904c7fd9f0e381145721d99067bfc88`.
Native compiler: Debian clang 19.1.7 (3+b1), x86_64 Linux. PATH included the
verified native staging LLVM 19 bin directory; LD_LIBRARY_PATH contained LLVM
19 and architecture-specific staged libraries; BLOOD_CC resolved to clang-19.
No dependency download or external network action.

Independent oracle used already-installed `libnettle.so.8.10` SHA3
permutation, Python ctypes/struct/hashlib, SP800-185 framing and fixed
published test vectors. Its separate implementation verified NIST's
cSHAKE256 Email Signature public known-answer, the upstream Rust literal
matrix/directHeavyHash test, and five complete archived TN10 header IDs and
their target comparisons. Five incomplete archived per-hash projections
were rejected by canonical identity mismatch. Original nonce values never
changed; one deterministic timestamp+1 case proved the invalid comparison.

```
$ python generate.py --check
fixtures ready: 5 genuine archived header vectors
$ blood check
ok: check
$ blood lint
ok: 0 lint findings
$ blood test --engine vm
ok listed=0 picked=18 executed=18 passed=18 failed=0 skipped=0 refused=0
$ blood test --engine native
ok listed=0 picked=18 executed=18 passed=18 failed=0 skipped=0 refused=0
```

Tests are 1 literal matrix expected digest, 2 specialized domain cSHAKE
digest vectors, 5 captured successful checks, 1 timestamp mutation negative
including old identity rejection, 1 zero-target rejection, 5 incomplete
projection rejections, 1 target comparison boundary suite, 1 zero seed guard,
1 finite matrix-rank suite.

Fixed archived five-header oracle values (proof column is raw little-endian
digest byte order, not reversed text):
```
archive 0 8fd74661768b785833da64364a6091a2415d3c925c97a544f0c88ee9e0a33860 pre=530c4394fa3520791b0857619d40f21510bb0b84ade2f9daa051afc8baaac41e pow=f415a77cd79ba469420a05cd4a29b878c68ee5d0d3c6c49d517c9abaa1010000 attempts=1
archive 1 8573dfbcbf3d6ad6e78d3240ea0a8180eda77d2877142c7f6ebd0a1f1b797b81 pre=5176aa5112e78581d99e542fb0f1e60eb9ba38e785b1a34b3a8e2c1ace09e77a pow=e3b1fab89893995b553cfb7ed5dca04cdcda2893ed5e6aeb3475e1e7f9010000 attempts=1
archive 2 c994f12f738eb2c23db2347dc58c9ebc615a173dddb3a6b3d16b36ee336ab24b pre=662e1f148c90eed1454195762855e25e6e7c1581a3969cff318b00f8bc746583 pow=1131bbc9de90ab68007affbf27818f5e1f2df8242a3401f73f73abd228050000 attempts=1
archive 3 0f7dca5dd504454bad2e1ea23586af96ce2dc7e5b7b8b8a5902162e421146162 pre=74335fa1a8d5527aa431ce3f662fc39588d8e06e1a9b3e8190a7882c1f556c8f pow=5cf8052127066d7760e4a2528906d7e43900b74a18d625fa376e4dc820000000 attempts=1
archive 4 2816b7f9ae7b7eca3cdb0c3de96c2976a23f2178ccf6c2e8b469b751b028fabd pre=5941f0308e3ce95dfc84c2dd2823d6af301b998d6607895ed815d49d124f84be pow=8988a8910c68d300f08d514280141813600ea7681c4dac473f721b5857060000 attempts=1
fixtures ready: 5 genuine archived header vectors
```

Actual archive fixtures are historical data from
`blood-port/live-header-fixtures/fixtures/tn10-getblocks.json` and
`tn10-headers.json`; no fresh network access and no live node. All five full
header identities match independently computed BLAKE2b values. These are
claimed target checks only. DAA, genesis exception, state, validation of
network rules, live sync and acceptance are not covered.

Tested source SHA-256:
```
ff96f5828e13cad3cb30b1cea2885b77dd4cfdee5545bdb64e713637539a4ed1  pow.blood
da7fccc284e7e8cd74e39448808ec62fed2935608625af9d930805560a5ca6d5  header.blood
ce91d6971e207b63b5f5c91feda9f7270a96c8748bbd291ebbdc5a66b0c0205d  target.blood
29d829b0655f9d0cfb121f0c1d1d0871e0af54f7075ecd79bd09e5fd1a954cfa  pow_tests.blood
77054f42effae722d88dcccaeb938c7e4c1325ddd6465722317dee6700ea56e4  generate.py
```
