# Script static budget, P2SH policy scanner and ZK resource boundary

Blood-native, pinned to Rusty Kaspa v2.3.0 commit
[2607c4629fe3eddad4e957247c6955358fc96e04](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04).
New source-only module. No prior script/crypto/chain-sequence implementation
changed; the inspectable overlay is staged from the exact previous pin.

## Implemented

* `kaspa.script_budget.estimate`: original static sigop and ZK estimator,
  including P2SH last pushed redeem extraction, partial parse semantics,
  signature/SPK byte heuristic and checked/saturating total arithmetic. The
  result includes original named sigop upper count, ZK units, total estimated
  units, smallest covering u16 budget, and parse completeness. The matching
  previous opcode bytes (not executed stack values) determine original static
  ZK cost. An inactive branch is still counted by this purely static estimate.
* `p2sh_sig_scanner`: separate actual relay standardness scanner; recognizes
  both raw-stack CHECKSIG variants, small integer opcodes and nonminimal
  signed-magnitude pushed multisig counts 1–20. A malformed redeem script
  returns zero as upstream, unlike the static partial-prefix estimator. P2SH
  classification is the original 35-byte pattern, not redeem verification.
* `covering_budget` uses the original free 9999 units, 10000 units per
  commitment, bounded u16. `rounded_budget` is the distinct original
  ScriptUnits→ComputeBudget ceil conversion. Exact max and overflow tested.
* Important original edge case: the static count helper includes Op16 but
  the pinned original `to_small_int` asserts a half-open OpTrue..Op16 range.
  Compiled original actually panics in the count16 cases. Blood explicitly
  returns `OriginalOp16Panic` rather than crashing; relay scanner remains
  correct. Original static count also omits from-stack signature checks;
  this is reproduced as a compatibility diagnostic, **not** represented as
  safe runtime execution limit or permission to accept. Estimates never
  authorize scripts, fees or state writes.
* `OpZkPrecompile` 0xa6: actual original tag parsing (missing stack, missing
  tag bytes, wrong length, unknown type), costs: Groth16 14,000,000 units,
  R0Succinct 25,000,000; gate before proof evaluation, original inactive
  branch behavior. **All active correctly budgeted proof tag executions
  return explicit verifier-unavailable** after metering. No mock verifier
  success, proof fabrication, execution or cryptographic verification. The
  pinned original source marks both systems deprecated due to security
  concerns. They must not be quietly enabled; actual safe supported
  cryptographic verification remains a gap. Invalid tag/underbudget errors
  still occur at the original precedence. Prior real public Schnorr
  verification and archive selected-chain d4 semantics continue to pass in
  the combined VM.

## Differential evidence

Independent Python byte parser produces 78 exact original/public synthetic
script cases including the original public signed mainnet multisig and P2PK
witnesses, original scanner tests for canonical and explicit pushed counts
1–21, partial/malformed scripts, from-stack ops, static ZK tags, exact original
panic guards, saturation and no-push controls. 13 u16 budget boundaries, seven
tag cases, and eight active ZK tag/meter boundaries. Original Rust
1.85.1 compiles the exact selected SDK estimator, P2SH scanner, parser wrapper,
to_small_int, deserialize_i64, P2SH class, tag parser and cost, original
OpZkPrecompile body, ScriptUnits/ComputeBudget and RuntimeResourceMeter.
The small standalone opcode-data deserializer is adapted from the pinned
opcode macro's lengths and exact original opcode constants; the verifier
sentinel refuses execution instead of invoking any deprecated cryptographic
backend. It is not a full upstream Rust VM test. Exact 106 outputs match the
independent controls, including two explicitly caught original count16 panics.

Blood 0.0.22 VM 8/8; Clang/LLD19 native release 8/8. Includes original
public Schnorr regression, exact archive-bound d4 positive, missing active
tag/error/cost constraints, inactive branch skip and unsupported verifier
refusal, scanner read-only boundaries. Check passes; lint has two nonblocking
advisories (value-copy declaration and inherited multisig loop); compiler
refused all 3 private runner/scanner bypass attempts. These are bounded
diagnostics using original public and synthetic inputs, not a new node,
signing workflow, or current authoritative transaction context.

## Reproduce

From repository root, obtain pinned public sources:
`python3 blood-port/cli-replay/fetch_public_corpus.py`. Use pinned Blood
0.0.22 and local Clang/LLD19; run
`bash blood-port/script-budget-policy/test.sh`. Optional
`RERUN_RUST=1` with RUSTC set to the verified original reference toolchain
(rustc 1.85.1) compiles the independent exact-source Rust test offline.
`stage.py` uses previous chain-sequence stage, verifies the previous
interpreter overlay SHA, and adds the minimal tag/meter behavior. Source and
40 staged files are SHA-pinned. No production/private keys, real signing,
network/funds, live state, mining or publication is part of this package.
