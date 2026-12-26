# Ordinary zero-output transaction context

A previously missing positive consensus rule in the Blood port of
Rusty Kaspa v2.3.0 ([2607c4629fe3eddad4e957247c6955358fc96e04](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04)).
Original isolation does not require any outputs. Its populated output
value sum is consequently zero. For bounded valid positive input cells,
both original contextual storage-mass formula paths return zero, and
the original fee is the full input sum. This is different from an output
**with value zero**, which the original rejects. There is no special
"burn opcode" and no new consensus rule. All source fixtures here are
synthetic, not real spendable inputs, transactions or signatures.

## Implementation

The old Blood contextual mass calculator and general-script/covenant
context had explicit lab minima of one output. This independent stage
first verifies all 62 prior covenant-lane-body staged source hashes,
then removes exactly three minimum-output conditions in its disposable
source stage: storage-mass calculation, v1 native/user-lane covenant
context, and v0 general script context in the user-lane VM copy. Nothing
in the earlier source tree is edited. Other bounded minima/maximums,
input availability, zero-valued/too-large amounts, duplicate inputs,
maturity, absolute and relative locks, mass commitment, covenant grouping,
actual VM budget and every input script are still checked.

The original harmonic/arithmetic calculation is used directly, not a
special case that skips input validation. An ordinary canonical
empty-output transaction passes the existing exact body isolation gate
and retains its original full hash, ID, compute/transient mass and
storage commitment. The new review dispatches to actual existing
general v0/v1 native script execution or v1 user-lane VM using the
transaction copied from that sealed body; it requires runtime result
for every input, zero computed/committed storage mass, no outputs and
reports the exact fee. Existing script versions, opcode limits and
unsupported verifier restrictions remain unchanged. Prior narrow
standard-P2PK-only contextual adapters remain separate and retain their
original limitations. This is a supplied-context diagnostic, not
current acceptance or a capability to spend.

## Verification

19 explicit independent synthetic case vectors, including one input
harmonic and three-input arithmetic formula, larger plurality, v0,
v1 native, v1 user lane with nonzero gas, v1 supplied covenant-bearing
input with no output continuation (its actual program allows this),
mature/immature coinbase inputs, wrong mass, zero-value output,
positive-output neighboring control, duplicate input, no inputs,
absolute and relative boundaries. Actual scripts include OP_TRUE,
OpTxOutputCount compared with zero, failed OP_FALSE, nonexistent output
index0 and second of two inputs failing. Zero input cells and zero-valued
output cells still reject in the calculator. Missing/spent supplied
context and missing activation refuse. Independent canonical preimages,
IDs, full hashes and Merkle roots are computed through the exact pinned
prior independent Python encoder, and compared by native Blood.

Actual original Rust 1.85.1 compiles the full original isolation
implementation including its free helpers, full header-context
implementation, populated fee validation orchestration, original
amount/sum/maturity/mass/sequence methods and contextual mass calculator
including UtxoCell conversions. All 19 results match the independent
expected status and successful fee/storage0. The exact
OpTxOutputCount and OpTxOutputAmount method bodies are also compiled,
with typed transaction, stack and VM adapters: count checked in all
19 cases and nonexistent index0 checked in 17 empty-output cases.
The original Rust contextual covenant and script callbacks are
ordering controls only, not a full Rust interpreter; Blood separately
runs all supported actual supplied programs. No real signatures or
production UTXO state are included. No full Rust node claim.

Blood 0.0.22 check and lint passed (0 findings), grouped VM3/3 and
native Clang/LLD19 release3/3, all cases; fresh source-only stage
reconstructed and all 66 staged files matched. No binaries bundled.

## Reproduction

From the repository root fetch pinned public reference inputs:
`python3 blood-port/cli-replay/fetch_public_corpus.py`. With Blood 0.0.22
and local Clang/LLD19 run `bash blood-port/zero-output-transaction-context/test.sh`.
Optional `RERUN_RUST=1` and RUSTC for local rustc 1.85.1 reruns the exact
reference compilation. The runner verifies only source bytes and the
bounded synthetic diagnostic, no external peers, signing, broadcasting,
current admission, actual funds, state mutation, or trusted-chain
authority. The original historical profile is not changed.
