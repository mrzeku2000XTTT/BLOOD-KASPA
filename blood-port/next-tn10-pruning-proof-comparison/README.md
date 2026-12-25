# TN10 pruning proof comparison: exact continuation parity and local defender gate

This advances the existing native Blood MLS comparison without replacing
any already verified consensus component. Reference remains official Rusty
Kaspa v2.3.0 `2607c4629fe3eddad4e957247c6955358fc96e04`, specifically
[pruning_proof/validate.rs](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/pruning_proof/validate.rs).
The exact original `ProofLevelContext` methods and
`compare_proofs_inner` are compiled verbatim in a standalone Rust oracle.
The surrounding immutable store/Uint192 fixture adapters do not represent
a live or authenticated Rust consensus instance.

The source-pinned existing `pruning-proof-comparison` Blood comparator remains
unchanged. The oracle independently verifies prior generated proof graph
fixtures and explicitly labeled synthetic compact-store boundary records.
A separate native local-authority gate enforces that **a cropped current
proof cannot reach the conditional MLS comparator** merely because the
local stored proof is still genesis.

## Part 1: exact strict source comparison

The compiled source continuation and Blood comparison agree on the
direction and exact saturating Uint192 period/work quantities:

- Local pruning-period work = saturated subtraction of defender relay work
  by its global pruning-point work. Challenger relay work is explicitly
  still claimed until independently verified.
- Compare eligible challenger scores >= **2*M** in **ascending** level
  order. First qualifying level with common ancestor decides immediately.
- The source common-ancestor walk follows the challenger's selected chain,
  looking for store membership in the defender, even off the defender's
  selected chain. A shared header off the challenger's selected chain does
  not satisfy the condition.
- Work diff from same common hash uses each proof's own local accumulated
  work. Add pruning-period work with exact 192-bit saturation. Challenger
  must be **strictly greater**. Equal/fully saturated sums favor defender.
  Higher-level strength cannot override the first eligible shared-level
  failure.
- Only when no eligible shared level exists is the configured-defender
  genesis exception considered. The final no-common threshold scan goes
  **descending**; challenger >=2M and defender <2M at a level is necessary.
  Otherwise `NotEnoughHeaders`.

**31 actual source comparison vectors** matched each independently
generated full Blood receipt (result, reason, decisive level, common
identity, six exact work amounts): 22 existing derived graph fixtures
(6 upstream DAG fixture views and 16 synthetic proof views), plus 9 new
typed compact-store reference cases at **the real M=1000**, including
1999 vs 2000, adjacent-level first failure/success, saturation, differing
challenger/defender chain membership, and the highest qualifying level.
The nine compact-score fixtures are intentionally *synthetic comparator
boundary inputs*; they do not have 2000 actually derived headers and
never enter the full validator. Existing bounded full-graph fixtures
continue through the complete conditional `compare_trusted` path.
Additional 5 existing trust/shape/arithmetic negatives also executed.

**36/36 Blood VM and 36/36 native tests passed**, typecheck and lint clean.
Receipt: `comparison-verification.txt`.

## Part 2: actual local defender vs actual incomplete challenger

`local_gate.blood` adds `kaspa.tn10_pruning_comparison.compare_cropped`.
It takes the prior opaque local predecessor authority, not a caller's
claimed proof hash/cumulative work. The actual isolated official v11
genesis capture is revalidated and its canonical local checkpoint image
reopened. Its independent **full 251-level genesis proof** authentication
and exact seal must already be internally established by
`attest_genesis_pruning`; a missing proof or wrong independent pin refuses.
Only the genuine local genesis is authenticated and immutable.
The function specifically guards that state and cannot assume a future
non-genesis locally stored proof is valid.

The challenger uses the actual source-pinned non-genesis headers 7 and 162
from the earlier captured high-level proof slice. Their original
fixed-nonce canonical PoW has been independently regenerated and
validated. One observed level 21 contains a two-row retained graph;
M=1000 and the real configured 251-level requirement remain unchanged.
The challenger therefore has **0 qualifying levels out of the required 251**.
The source's conditional defender-genesis shortcut is withheld:
`actual_comparison_performed=false`,
`superiority_receipt_issued=false`, `import_allowed=false`.
No fictitious work/substitution or local-state promotion.

The actual gate checks missing defender proof, invalid pin, and the real
cropped challenger blocker, then verifies the original local known-status
row did not change. Both **1/1 native and 1/1 VM** tests passed including
the original local 251-level genesis authentication and two actual
challenger PoW checks. Clean typecheck/lint.
Receipts: `local-verification.txt`, `local-vm-verification.txt`.

## Reproduce

The verifier pins all prior comparison source, generator and Rust source
files by SHA-256. Run the independent comparator and the actual local
gate on the approved Blood 0.0.22 and native toolchain:

```sh
python3 compare_verify.py --rust-root /path/to/pinned/rusty-kaspa-v2.3.0
python3 local_verify.py --engine native
python3 local_verify.py --engine vm
```

The first compiles original comparison code and checks both engines on
a temporary package. The latter uses the earlier exact genesis
checkpoint authority and level-slice staging (libnettle for the public
independent fixed-PoW oracle), with no source changes or public connection.

The local genesis proof is real; a genuine complete **current** challenger
and current historical authority remain unavailable. This is not a
successful current proof comparison, full MLS consensus, expected DAA
authentication, pruning import, live synchronization, UTXO adoption,
signing, mining, or a new chain.
