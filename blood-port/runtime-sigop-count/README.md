# Exact runtime sigop-count diagnostic (separate from committed validation)

Blood-native source-only implementation of the previously missing
read-only `get_sig_op_count` behavior of pinned Rusty Kaspa v2.3.0
([2607c4629fe3eddad4e957247c6955358fc96e04](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04)).
Original `get_sig_op_count` executes the actual input script with
`TxScriptEngine::from_transaction_input`, whose wrapper uses
`ScriptUnits(u64::MAX)`, **not** the input's declared compute/sigop
commitment. It returns actual executed signature attempts on successful
execution, not the static maximum or the number of supplied signatures.
A low-commitment script can therefore have a valid count while still
failing committed-budget consensus validation.

The prior Blood general VM already tracks actual signature attempts in
the committed path; this stage verifies all 40 previous source pins,
then copies its interpreter under a separate namespace. The only
interpreter behavior change is a private alternate meter limit for
count mode; all original committed-bound entrypoints still use the
same commitment. No transaction fields, witness or digest are revised.
The public `count_input` performs the existing bounded v0/v1 native
context checks, executes the real script under the separate maximum
limit, exposes u16 saturated count and consumed units alongside the
original commitment/overrun diagnostic, but never issues a validation
capability or sets `validated_under_commitment`/current authority.
Failed script execution returns an error, not a successful count.
The input-index check is an explicit safe refusal instead of the
original malformed-index panic. Existing context, program/stack
bounds and unsupported opcode/version/deprecated verifier restrictions
remain. This is a bounded native-subnet diagnostic; it neither changes
the other script paths nor claims unrestricted original interpreter parity.

## Verified actual Blood cases

* Previously pinned public Schnorr and ECDSA from-stack signature
  positives (original public script-vector count controls 678/679):
  committed budget9 permits 99999 script units. Real unlimited-meter
  execution verifies each unchanged public signature and measures count1,
  109701 and 109801 units respectively; actual ordinary entrypoint still
  refuses the pre-verification 109700/109800 charge. No signing or
  transaction mutation.
* Genuine original public v0 P2PK signed fixture: count1, actual 100001
  units, allowance109999, unchanged witness and transaction commitment.
* A false branch containing CHECKSIG executes no sigops; its static
  upper bound is1. Empty transaction signature produces false without
  a sigop; the synthetic script inverts that false to clean true.
* Missing UTXO, invalid input index, active false stack and active
  missing signature operands refuse. Committed path remains bounded.
* Genuine upstream original public signed v0 P2SH 2-of-4 case verifies
  four actual ordered public-key checks, not two signatures; count4,
  400304 units, allowance409999. Native-only test because the earlier
  pinned VM has a suitable resource cap for repeated expensive
  verification; no claim of same VM-scale performance.

These four public fixture constructors are copied unchanged from the
SHA-pinned previous general-script source; all other controls are
synthetic. No private keys or newly generated signatures.

## Independent original Rust controls

Rust 1.85.1 compiles exact original `get_sig_op_count`,
`from_transaction_input` unlimited constructor wrapper, EngineFlags
default, Gram→ScriptUnits conversion, RuntimeResourceMeter, OpCheckSig,
both from-stack signature opcode bodies, and original ordered
`op_check_multisig_schnorr_or_ecdsa`. Nine exact cases compare
remaining-budget failure status, count1/0/4, low commitment vs
unlimited count, late ordered-multisig NULLFAIL, and false script.
The constructor interior and typed stack/parser/branch adaptation are
small independent fixture adapters; the original wrapper invokes them.
Deterministic verifier callbacks model known signature/key match,
not full Rust secp verification; the actual Blood interpreter verifies
the pinned immutable public signatures independently. Not a full
original Rust VM or node test, and no production bypass is introduced.

Blood 0.0.22 check passed; lint one existing nonblocking multisig
search-loop advice. VM5/5; native Clang/LLD19 release6/6 including
genuine 2-of-4. 3/3 compiler privacy probes refuse the private unlimited
or checked runner, including same-namespace spoof. Fresh exact 45-file
VM source stage and 46-file native stage verified; all earlier package
sources unchanged; source and receipts only, no binaries.

## Reproduction

Obtain pinned public sources at repo root
`python3 blood-port/cli-replay/fetch_public_corpus.py`.
Use pinned Blood 0.0.22, local Clang/LLD19;
`bash blood-port/runtime-sigop-count/test.sh`.
Optional `RERUN_RUST=1` with local RUSTC 1.85.1 recompiles the exact
original differential in isolated scratch. No real signing, funds,
broadcast, current network peers, current state/admission, or deprecated
proof verifier execution.
