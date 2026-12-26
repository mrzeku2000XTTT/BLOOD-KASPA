# Archive-rooted script admission review with budget and sequence context

New Blood-native source-only integration of pinned Rusty Kaspa v2.3.0
([2607c4629fe3eddad4e957247c6955358fc96e04](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04)).
Reuses opaque original historical source/child proof, the actual previous
signature verification, exact budget policy, and general script VM including
the declared-header chain-sequence opcode. No preceding production source
modified. No current admission or storage change.

## Native original signed archival integration

The original archive is normalized current Rust public Go-reference test data
under a Devnet override: skip-PoW, maturity 200, storage coefficient 10000,
byte/script/sigop mass parameters 1/10/1000. This is **not** current 10-BPS
maturity1000/storage1e12. The new wrapper consumes only the exact opaque
`kaspa.historical_tx.Bound` or previously verified `ChildProof`; its staged
read accessor returns a copy of the exact original body/identity and cannot
issue roots. Input is populated from the actual authenticated archival UTXO
record or existing accepted child proof. No caller-created Spend receipt can
reach the private VM runner.

`review_own`: populated numeric gates in original order before the prior
archive signature review, then exact runtime script execution, recomputed
original sighash, and comparison with source's previously verified fee/mass
and runtime receipt. A source body's own transaction is NOT assumed accepted
in a later block. `review_accepted`: consumes a genuine sealed child acceptance
proof, matches its accepted source transaction ID/full hash/ordinal to the
original source's body, and independently repeats ordered accounting/runtime
review at the actual child DAA. It does not reapply a diff or authorize a new
state. `Review` is sealed, read-only and explicitly current_authority=false.

Actual native source checks:

| source | exact rooted UTXOs | signed ordinary txs reviewed | fee/storage |
|---|---:|---:|---|
| Custom450 row212 | 205 | 1 | 1 sompi / 0 |
| Custom450 actual accepted child214 | 211 | accepted row212 ordinal1 | 1 / 0 |
| Goref1060 row207 | 201 | 2 distinct original ordinary txs | 1 / 0 each |

Custom450 prior root
`bb50eae8c724445d5dcbab5df505b986d47fbdec9b4339d4e8315dc547e9023a`;
actual child successor root
`147704e523eb3aec34d20df7cb608d7a504bfd6b84287014f905732fa9e9caa8`.
Goref1060 prior root
`efc0f316fbebe7c4217c45392dd6c73da5f0886001eaaadd86dbd3d24c43dadf`.
Custom full original input amount 44,000,000,000 sompi, accepting DAA6,
original source DAA210 and accepted child DAA212, exact prior signature digest
and output set. The own and accepted-child receipt stay distinct. Native
tests recompute exact original source/child roots via prior Blood archive
engine, no mock UTXO authority. No new signatures. Original signed v0 scripts
require **100001** measured script units, allowance **109999**. Static heuristic
estimates **110000**, correctly not used to reject these genuine valid historic
spends. Computation/transient Custom source: 2036/1264. The archival ordinary
scope remains original native single-input v0 P2PK, zero locktime, not arbitrary
archival scripts or v1 activation. No synthetic PMT is treated as actual:
locktime zero/P2PK makes it irrelevant.

## Ordered numeric/context and v1 review

`kaspa.archive_admission_rules.ordered` is a standalone bounded populated
diagnostic, **not** authority; it requires exact view ordering and represented
DAA domain, then maturity → checked input/output totals → exact storage mass
(commitment) → sequence lock. Original isolation/population precede these
gates. Real archival wrapper supplies fixed profile. Unknown/future view or
bounds refuse rather than inventing arithmetic authority.

`diagnose_v1` separately composes current-parameter caller-supplied v1
context, exact covenant checks, fee, mass and original static budget review,
then actual general script execution. It returns both runtime and static
estimates, never a rooted acceptance token (root_authenticated=false,
current_authority=false). A diagnostic static Op16 reference panic is typed
refusal; it is **not** an original consensus script check. Static estimator
does not constrain valid runtime execution. Actual archived d4 selected-chain
declared-header context works in a synthetic v1 program; absence of accessor
fails closed. Exact contextual mass is checked before script; wrong genesis
covenant ID precedes unsupported ZK active gate; inactive ZK branch skips.
Deprecated proof verification remains explicitly unavailable after correct
tag and budget; no unsafe verifier activated. No actual signed v1 archive
positive claimed (existing original signed archival cases are v0).

## Exact differential and tests

Independent Python pins both original public archive gzip files and the
previous exact source/root receipt; extracts original body output values,
previous coinbase outputs/scripts, sequences, DAA, and fee/mass inputs for
four actual source/child records plus 18 synthetic rule controls. Exact
original Rust 1.85.1 compiles the populated transaction orchestration,
maturity/input/output/mass/sequence gates, covenant callback order,
original plurality/KIP9 storage calculation, and original constants. Four
additional endpoint-order controls with callback sentinels verify mass/
sequence before covenant/script and covenant before script. Rust adapter is a
typed populated view; covenant/script callbacks there are not real Rust
verifiers, and no full upstream VM is claimed. Actual Blood covenant/scripts
and signed root integration independently execute their real implementations.

Blood 0.0.22 VM 8/8 (rule and v1 diagnostic + public signature regression);
native Clang/LLD19 release 10/10 (adds two rooted original archive tests with
three distinct original signed transactions and one actual accepting child).
Original Rust/Python exact 26/26 ordered controls. Check passes; lint shows
three nonblocking advice messages (two control records and inherited
multisig loop). Compiler denied 5/5 forged-review/private runner/authority
probes. No root proof is issued on arbitrary synthetic data.

## Reproduction

From repository root:
`python3 blood-port/cli-replay/fetch_public_corpus.py` (original public
archive and pinned Rust reference source files). With verified Blood 0.0.22
and Clang/LLD19 run
`bash blood-port/archive-script-admission/test.sh`; use RUSTC and
`RERUN_RUST=1` for independent original comparison. Stage uses already
frozen budget VM source overlay, prior archival source and receipts. The
same exact header parser/hash source used by historical replay is shared from
the prior archive-authority package, not compiled twice under two namespaces.
All 70 native-stage sources are pinned, VM excludes the two rooted native
test/fixture additions. No private source, key, binary, signing, mining,
network, publication or real funds included.
