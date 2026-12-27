# Cross-review of the checked private original-only numeric schedule

Static source and independently source-derived arithmetic only. No new
Blood or original Rust compilation/execution, no new runtime cache,
no state mutation, new authority, transaction object, provisional UTXO,
keys, signing, funds or network. Existing typechecked schedule and
native verified original roster are unchanged. The correction below is
**source-only UNRUN**, not a corrected runtime build.

## Original bounded arithmetic

All six exact original Rust v2.3.0 source hashes match. In the narrow
Devnet v0 single-signature, exactly one standard 34-byte Schnorr output
case, original source accumulates unsigned estimated serialized bytes
plus 66-byte signature allowance, compute commitment 1000 per input,
script size contribution and normalized transient mass. The resulting
noncontextual bounds are 499,134 at 446 and 500,252 at 447.
The original overflow UTXO is stashed first on the next generator poll;
the next stage consumes previous numeric output order. The bounded
port has the same count partition for this finite preselected original
roster. Real generator priority selection and arbitrary payment/mixed
script/payload/fractional rates are outside this narrow scope.

The original minimum relay fee is 100 sompi/mass (for nonzero mass)
plus max with the fee-rate product. The supported **integer** fee rate
is 0..1,000,000. Relay mass <=500,000, so the product <=5e11,
strictly below 2^53. Converting these exact integer operands/product to
binary64 and truncating produces the same result. There is no reason
to claim fractional fee-rate compatibility here. All 447 cardinalities
and 4,460 selected integer fee products matched. The one-output relaxed
consensus formula uses harmonic input subtraction; with standard
plurality1 the SDK storage parameter is 10^12 and storage cofactor1.
This is not the historical serialized transaction mass parameter10,000.
No contextual value can cause a hidden checked-integer overflow:
8192 bounded positive original inputs times max harmonic term10^12
fits u64 (8.192e15), total checked <= MAX_SOMPI (2.9e18), audit bytes
<=802,816, fee cumulative at most 20*5e11 before tighter cap,
and standard mass aggregate at most 20*500,000. First-stage groups
<=19 and second-stage numeric outputs fit one final group. All
cursor/count additions follow remaining-length guards. Strict fee
ceiling and source-value checks avoid unsigned underflow. No-op dust
estimate is not a paid fee (original final dust heuristic603*100).

The exact existing public archived source receipt was decoded and
hash-verified in memory only. Two implementations of the reference
source stash polling and the port-style cursor arithmetic predicted
identical outcomes for both real row5000 input orders, nine cardinality
prefixes and five integer rates: 90 cases, 67 complete, 13 insufficient,
10 fewer-than-two no-op. Both prior 447 cases match all earlier expected
step fields. These are source-derived oracle comparisons, not an executed
Rust/Blood runtime claim. No actual two-input eligible pair in this
fixture fell in the narrow no-op dust sum band; do not invent a real
historical pair for that test. Keep the already-existing synthetic
arithmetic-only dust test clearly labeled as such.

## Private exact numerical checker hardening

The current private binder always invokes the existing trusted
scheduler on its exact sealed original-record order, and the
current geometry checker compares partitions/conservation and cap.
No public raw schedule entrypoint or present authority flaw found.
But a future internal caller could mistake the geometry checker as an
independent exact fee/storage proof. It is not: a source-derived model
showed two **balanced diagnostic counterexamples** on the actual prior
smallest-first numeric schedule:
1. Reduce original first node's fee by one sompi, increase its output
   by one, adjust the final step's input/output and aggregate fee/final
   value accordingly. This satisfies geometry, cap and conservation but
   differs from original scheduler fee arithmetic.
2. Change the second group's contextual storage from 1429 to 0 while
   its noncontextual 1624 dominates. The same standard mass passes the
   existing geometry check, but the original contextual field is wrong.

The new source-only patch requires one exact re-derivation from the
same existing pure scheduler, under the exact supplied bounded integer
rate/cap and sealed original record order, then compares every schedule
field and typed Relay row before existing geometric checks. It reuses
the original pure scheduler instead of duplicating fee/storage formulas.
The private caller receives no new authority, and still cannot
materialize anything. The previous source-only typecheck receipt is
not silently reused for this changed code. Tests extend the unrun actual
rooted native schedule with both counterexamples and a mismatched
integer rate under a higher ceiling; existing equal-value outpoint
swap, wrong anchor, missing/duplicate and ordinal controls stay.

Future actual transaction materialization would additionally require
the same original Bound and FullState, explicit verified standard P2PK
change output script/version (not merely the current numeric standard
output assumption), actual canonical bytes and historical storage
mass, separate in-memory dependencies, and full privacy/regression
testing. This proposal adds none of those. No source helper or diagnostic
output is a wallet or acceptance authorization.

Reproduce cross_review.py with exact public archival checkpoint directory,
pinned original Rust checkout, prior scheduler source-pins json and
prior EXPECTED.json; it writes only aggregate numeric/source-derived
audit facts. Run harden.py with last checked schedule publication,
REVIEW.json, and new scratch output to regenerate two exact proposed
source replacements and diff. No compiler is invoked by either.
