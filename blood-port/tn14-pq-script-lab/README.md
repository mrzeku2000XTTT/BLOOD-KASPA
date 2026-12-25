# Testnet 14 experimental PQ opcode prefix gate

Separate from stable Testnet 10. Protocol reference is official Rusty Kaspa prerelease
v2.3.0-tn14.1 at `e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff`.
This is an independent native Blood implementation of a bounded subset of pre-execution
checks. **No verdict permits script admission**: even a correctly shaped invocation
with enough budget returns `NeedsExecution`, because verification, digest generation,
arithmetic, and complete execution are not implemented here. Use the correct
consensus-derived activation context; never trust a transaction to supply this flag.

## Coverage

- Activation classification: `0xdb OpSphincs`, `0xdc OpSigHash`, `0xdd OpWotsC`,
  `0xe0 OpBlake2s`, `0xe1 OpFieldAdd`, `0xe2 OpFieldSub`, `0xe3 OpFieldMul`,
  `0xe4 OpMerkleFold`, `0xe5 OpFieldDefine`. Reserved `0xde/0xdf` reject whether
  activation is on or off. All other byte values are outside the gate's scope, not
  proof of validity.
- `sighash`: activation, genuine transaction-input context, exactly one raw byte,
  six allowed flags. No transaction digest.
- `sphincs`: activation, twelve parameter tags in FIPS-205 order, 32-byte message,
  pinned charge table and affordability. Public-key/signature deserialization and actual
  pure SLH-DSA verification are not implemented. No accepted proof.
- `wots`: activation, tag zero only, 32-byte message/key, 1,728-byte signature
  (32 + ceil(256/5)*32 + 32), charge 139,000 units. No WOTS+C verification.
- `merkle`: activation, the four hash tags, value width, nonnegative index/steps,
  checked sibling length and optional address-prefix fit, exact per-algorithm
  block/padding pricing and saturating total charge. No digest generation. The gate
  consumes lengths only; it does not allocate data or iterate the step count, and
  it rejects prefix/data lengths outside the prerelease's 1,000,000-byte script
  element ceiling. This is not a general script-element check.

The API assumes already-present and typed decoded operands from a future script
machine, not arbitrary script bytes. Outer stack order/underflow, script-number
encoding, branch execution, global limits, real script resource consumption and
transaction context authentication remain requirements for runtime integration.
The returned number is a proposed charge, not a debit to a VM budget.
Existing v2.3.0 script execution remains unchanged.

## Differential verification

The independent harness compiles the exact opcode source prefixes, official
SPHINCS parameter tag and charge methods, allowed SigHashType decoder,
WOTS+C parameter/length declarations, and MerkleFold chain pricing from the
pinned release. A typed fixture stack and one-use budget double feed that
upstream code, which terminates before the relevant crypto/digest operation.
The WOTS prefix has explicit array-size annotations equivalent to the types
inferred from the subsequent verifier. The synthetic inputs are not signatures.

Compiled **Rust 1.95.0** vs **Blood 0.0.22 VM and native**:
- 3,072 complete flag-byte/context/activation/length combinations.
- 336 SLH-DSA parameter/message/budget cases.
- 324 WOTS+C tag/message/key/signature-length/budget cases.
- 1,200 MerkleFold pricing/shape cases, including zero/high step counts,
  overflow/address limits and varied seeded random inputs.
- 22 opcode activation/reserved cases.
- **4,954 exact reason/charge comparisons per engine**, 295 stopped at the
  required-execution boundary, not reported as success.
- **23/23 VM and 23/23 native tests; typecheck and lint pass.**

See actual output in `verification.txt`.

## Reproduce offline

With a locally available exact upstream checkout, copy these source files into
an empty temporary directory retaining the indicated basenames. These are the
files checked by full SHA-256 in `verify.py`:

- `crypto/txscript/src/opcodes/mod.rs`
- `crypto/txscript/src/opcodes/sphincs_plus.rs`
- `crypto/txscript/src/opcodes/wots_c.rs`
- `crypto/txscript/src/opcodes/wots_c_params.rs`
- `consensus/core/src/hashing/sighash_type.rs`

Reference: https://github.com/kaspanet/rusty-kaspa/tree/e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff

Then, with the pinned Blood toolchain, native compiler dependencies, and Rust
available on PATH:

```sh
python3 verify.py --source /path/to/temporary/pinned/files
```

The verifier compiles a throwaway source-pinned Rust oracle and emits test inputs
for both Blood engines in a temporary directory. No network, signer, funds,
private key, live peer, proof-of-work or production acceptance is involved.
This is a preparation checkpoint for a complete independent Blood script engine,
not TN14 consensus compatibility or a PQ-secure wallet.
