# v0.10 bounded script execution subset

Actual Blood parser/stack evaluator for a bounded, transaction-independent
subset of Rusty Kaspa v2.3.0's version-0 script language. Public/synthetic
fixtures only; no keys, real signing, network or funds. Not a full script
engine, transaction validator or accepted-spend proof.

Pinned references:
- [TxScript engine execution and clean stack](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/crypto/txscript/src/lib.rs)
- [Opcode behavior](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/crypto/txscript/src/opcodes/mod.rs)
- [Opcode parsing/serialization](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/crypto/txscript/src/opcodes/macros.rs)
- [Stack and signed-magnitude encoding](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/crypto/txscript/src/data_stack.rs)
- [Resource meter](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/crypto/txscript/src/runtime_resource_meter.rs)
- [Original complete script fixture corpus](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/crypto/txscript/test-data/script_tests.json)

## What is implemented

- Bounded byte parser with byte offsets, direct push 1–75, PUSHDATA1/2/4
  little-endian lengths, exact consumed payload, malformed-size and
  malformed-data distinction. Nonpush bytes are parsed as one opcode;
  parsing alone does not approve execution.
- Literal false, minus one and OP1..OP16; bytewise truth (including negative
  zero and noncanonical/nonminimal representations). Numeric decoding uses
  little-endian signed magnitude, accepts non-minimal values up to eight
  bytes, and canonicalizes computed results. An unencodable i64 minimum
  or overflow is a typed error, not a trap.
- Control NOP, IF/NOTIF/ELSE/ENDIF (inactive nested branches), VERIFY and
  RETURN; reserved and always-disabled opcode handling.
- Core data and alt stack transfers, 2DROP/2DUP/3DUP/2OVER/2ROT/2SWAP,
  IFDUP/DEPTH/DROP/DUP/NIP/OVER/PICK/ROLL/ROT/SWAP/TUCK, CAT, SIZE, INVERT,
  AND/OR/XOR, EQUAL/EQUALVERIFY; exact stack operation operand order.
- Checked numeric unary operations (1ADD/1SUB/NEGATE/ABS/NOT/0NOTEQUAL),
  ADD/SUB/MUL/DIV/MOD, BOOLAND/BOOLOR, numeric comparisons and verification,
  MIN/MAX/WITHIN. Boolean conditions use arbitrary byte truth; arithmetic
  booleans require numeric decoding consistent with the reference.
- Resource charge for supported opcodes (literal pushes and pure moves
  unmetered, copy/computed bytes charged 1:1; caller supplies explicit
  script-unit limit). Script pair applies the pinned nonstandard SPK
  surcharge of 100 units per byte beyond 35. No cryptographic-cost or
  transaction compute-commit derivation is implemented.

Public APIs: parse and next_opcode; truthy, decode_number and encode_number;
execute_standalone(script, units) and
execute_non_p2sh_v0(signature_script, spk, spk_version, units). Pair enforces
push-only unlocking script, preserves data stack across scripts, resets alt
stack and requires balanced conditionals at each boundary, then checks a
single truthy final stack value. Expression success shows only the supplied
pure script subset passed. The v0 suffix refers to **script public key
version 0**, not a claim about any transaction's version or validity.

## Bounds and deliberate refusal

The upstream stack-item bound of 244 is preserved (data + alt stack).
Additional laboratory safety limits: 131,072 bytes per script, up to 4,096
parsed instructions per script, 131,072 bytes per constructed item, and
1,048,576 live combined stack bytes. These are intentionally narrower than
network script limits and reported as LabLimit, not consensus rejection.
Operations count returned for inspection is cumulative across the pair.
The reference's always-disabled and always-illegal condition opcodes are
checked even in inactive branches.

A script using an unsupported opcode is refused even if it occurs in a
skipped branch; the complete Rust VM may skip it and succeed. Explicitly
unsupported are hashes, signatures/multisig, P2SH/redeem-script semantics,
substr, transaction/UTXO introspection, locktime/relative sequence,
covenants, ZK and other opcodes. Unknown SPK versions are reported as
unsupported (the actual Rust transaction engine has its own forward-
compatibility rule accepting unknown versions). Do not substitute this
laboratory refusal or success for consensus validation. Some source error
payloads are summarized by a category; separate numeric/location and
arithmetic errors preserve the relevant fixture distinctions. No Rust
binary was built/rerun for this checkpoint.

## Independent reference corpus and reproducibility

The checked-in source fixture already in the upstream archive contains
978 rows (955 executable records and 23 comment rows). The generator
reads that fixture and pinned opcode declarations. Static selection before
Blood execution excludes unsupported opcode bytes and unmapped expected
labels. It translates upstream decimal, raw hex and quoted short-form
tokens using the source literal encoding semantics, and uses corresponding
expected labels as the independent reference. The 3rd (flags) string is
ignored as in the pinned Rust fixture runner. Legacy test error labels
can match more than one concrete reference error; the mapping is explicit.
Unsupported and lab-limit cases never count as matching a reference pass.

Result: **651 of 955 executable reference rows** are selected across 66
Blood test groups, with 303 excluded for unsupported opcode scope, 1 for
unmapped label, and 23 comment rows omitted. All 651 selected rows matched:
464 expected successes, 187 expected categorized failures. The selected
subset covers primitive script behavior; does not establish all source
fixture behavior. Fixture SHA-256
be49304b40f56e83240f73be088626aa8e441a0b319372239bb5fe4911dc99aa.
Generated test source SHA-256
375001f6ca5e3fc19de7305286dd520f6d889e84b9909c031a54cb31dd28cbba
(re-generated and matched byte-for-byte). Reference corpus license is
retained as LICENSE-REFERENCE-VECTORS.txt.

16 additional hand-authored tests exercise parser offsets and lengths,
signed-magnitude borders, conditional skip semantics, dirty stacks, limits,
unsupported modes, explicit unit-meter boundaries, invalid arithmetic,
bitwise operations and push-only enforcement.

Executed using pinned Blood 0.0.22 (Linux VM and staged native Clang 19.1.7):
**82/82 test groups passed on VM and 82/82 on native**, no failures,
runtime skipped tests, or refusals; type check passed, lint 0. Each group
checks all listed rows with exact expected status (success or matching
source-style error category).

```sh
python3 generate_reference_vectors.py
./test.sh
./test.sh --native
```

The runner constructs a fresh temporary package and does not reuse verdicts.
If system temporary storage is constrained, set TMPDIR to a writable directory
on a volume with sufficient space; the successful final run used workspace
storage after the system RAM-disk filled with earlier build caches.

## Integration gate

Before use beyond this checkpoint: connect typed validated transaction
context, implement all remaining consensus opcode families and exact resource
metering, test fixed reference corpus and generated differential cases with
actual pinned Rust, add P2SH/activation/header/UTXO-context behavior,
prove VM/native/WASM parity and perform independent security audits (Blood
is pre-alpha). This package never signs or broadcasts.
