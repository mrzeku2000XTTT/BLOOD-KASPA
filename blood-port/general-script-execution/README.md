# General script execution: bounded offline native v0/v1 context

This independent Blood 0.0.22 module extends the earlier verified pure parser,
hashes, public secp256k1 verifier, covenant context and covenant interpreter. It
does not replace or modify earlier modules. The reference is the archived pinned
Rusty Kaspa v2.3.0 source, not a similarity claim. This is a **bounded script
program proof against a caller-supplied populated UTXO view and header/activation
context**, not network acceptance, transaction submission, wallet signing, or a
complete consensus node.

## Implemented

- Actual witness and spent UTXO script (or the P2SH redeem program authenticated
  by the actual script hash); push-only witness, stack snapshots, clean stack,
  explicit disabled/always-illegal checks before branch handling, conditional
  nesting/skip rules, stack/alt-stack, arithmetic/boolean/byte combining, and
  literal-vs-generated-byte resource accounting.
- The previous v1 checked native context, plus a separate v0 native context
  adapter with real legacy sigop commitment and signature hash (not re-labeled
  as v1). v0 supports no covenant-bearing UTXOs/outputs, no payload, no gas or
  non-native subnet. Both require a caller assertion of post-Toccata context.
- OP_SUBSTR (inclusive start, exclusive end), NUM2BIN/BIN2NUM (signed magnitude,
  nonminimal inputs accepted, fixed output padding with sign at the final byte).
  Index arguments accept up to eight numeric bytes, narrow to i32, and reject
  negatives; earlier covenant helper retains its narrower four-byte index bound.
- CLTV/CSV consume **raw unsigned little-endian up to eight bytes**, not script
  numbers, preserving nonminimal padding, DAA/timestamp threshold and finalized
  input rule, sequence disable bit and low-32 mask.
- All 24 contiguous transaction and populated-input/output introspection codes
  0xb2..0xc9. ScriptPublicKey introspection uses two-byte big-endian version
  followed by actual script, not a hash/wire encoding. Sequence pushes exactly
  eight little-endian bytes. Data access resolves the outpoint in the actual
  checked transaction rather than indexing the caller's supplied view order.
  Substrings, widths and bounds are checked. TxVersion, gas, and subnet can be
  observed; the currently supported context still permits only native / gas 0.
- Five actual hash opcodes, eight existing covenant introspection operations,
  real transaction CHECKSIG/VERIFY/ECDSA with correct v0/v1 digest, plus
  CHECKSIGFROMSTACK Schnorr/ECDSA over an actual 32-byte stack message. Empty
  transaction signature produces false with no sigop; raw stack verification
  requires valid signature shape. The public raw digest KATs are not signatures
  on these synthetic transactions.
- General ordered CHECKMULTISIG Schnorr/ECDSA and CHECKMULTISIGVERIFY. Actual
  stack count semantics include 0-of-0 / 0-of-N, up to 20 keys,
  preserve argument order, charge per actual attempted signature, early
  insufficient-key exit, and NULLFAIL if unsuccessful with any nonempty
  signature. No fabricated signature verdicts or keys.

Public entrypoints `execute_input(tx,view,ctx,input)` checks the whole context
then executes one input; `validate_programs(tx,view,ctx)` requires success for
every input. A single-input result is not a multi-input acceptance verdict.

## Boundaries

ChainblockSeqCommit (0xd4) is explicitly refused since an independently
validated selected-chain ancestry/pruning/depth/sequence-commitment accessor is
not wired to this interpreter. Deprecated ZK opcode 0xa6 is also refused. Both
remain fail-closed even in inactive branches (conservative divergence).
Known invalid opcodes 0xca and 0xdb..0xff may be skipped when unexecuted as in
pinned interpreter and reject if active. Unsupported previous-output script
versions conservatively reject rather than echo the Rust forward-compatible
acceptance rule. v0 covenant opcodes conservatively reject. No pre-Toccata
historical policy claimed. Network/storage authentication, chain integration,
mempool policy, coinbase spends beyond maturity checks, and full consensus
resource rules remain distinct. Actual stack byte cap, 128KiB script cap,
4096 decoded instructions per script, 128 input/output bound and 4096-view
bound are local lab caps not protocol limits. The `non_push_ops` report sums
across scripts and includes multisig pubkey count; it is not the reference
engine's reset-per-script counter. Within the imposed bounded script size,
even worst possible multisig key additions are below 1,000,000 operations per
script. Resource values use the pinned tested default 100000 signature-op
units and v0/v1 allowance; stronger network parameter/activation checks remain
needed. No developer key material, user-private checkpoint, or signing.

## Reproduction

`generate_vectors.py --check` checks pinned reference source SHA256 and
reconstructs selected exact upstream script byte/expected-label rows with a
deterministic parser, plus synthetic funded context and independent byte-unit
expectations. Original Rust JSON engine fixtures use zero-value mock state;
this module preserves their program and expected label but deliberately uses
an admissible bounded native v1 funded context. Exact source/expected vectors
are pinned in the generator. Real original **public** v0 signed reference
fixtures are used without changing their signed fields. The full 2-of-4
multisig native test is isolated from core VM due to the observed 64MiB VM
byte-work cap on repeated pure-Blood public EC operations. The separate
`bash test.sh --probe-vm-full` refusal (exit 2, executed=0) is retained in
`vm-full-probe.log`; it is not a test pass.

Run `TMPDIR=/path/on/disk bash test.sh --native` with Blood 0.0.22 and pinned
clang19 available. The script stages source-only dependencies in a fresh
workspace, runs check/lint and VM, adds the native-only full multisig fixture
and runs native. Use `verification.log` for the actual observed test totals;
unsupported or refused tests are never recorded as passing.

Observed: both source checks and lint exited successfully (one advisory
manual-for-else style suggestion, no lint failures). Core VM 190/190,
native 191/191, separate full-multisig VM refusal 1/1 (not counted);
native original upstream 2-of-4 P2SH verifies four attempts, 400304 used units,
409999 allowed, fee 10000, storage mass 0. The general interpreter's
independent original v0 P2PK proof and wrong-key mutation both passed.
The staged VM run completed before a concurrent edit to the test wrapper
interrupted its native continuation. The final wrapper passed shell syntax
check and the same source was re-staged for a verified native-only run.
