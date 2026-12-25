# Full sampled-window membership proof authority

Blood 0.0.22, pinned Rusty Kaspa v2.3.0 (2607c4629fe3eddad4e957247c6955358fc96e04). This package seals complete, independently reconstructed evidence only within genuinely available source scope. It is **not** an ordinary current TN10 header admission implementation: the required accepted predecessor/activation history and current processing pruning authority remain unavailable in the captured current data.

## Authority and exact proof gates

FullWindowProof and CurrentAdmission are opaque private-field types. The internal build function is private. A public Claim is untrusted and does not construct either capability. The only current FullWindowProof issuers are:
- seal_genesis: actual configured immutable TN10 genesis Bootstrap with verified exact empty UTXO seed and the special empty DAA/PMT windows. This is genesis-only complete history; genesis is an exceptional configured anchor, not an ordinary PoW measurement. It cannot certify the missing history of a distant current header.
- seal_archive: preexisting opaque verified 320-row original public custom Devnet archive replay, re-bound to exact known ordered canonical header ID commitment 0cd442f4e70d686e7e67a2fd7605dd2ed9d3029a7fa1209d6b9e06dfc8cde3af. Underlying archive constructor independently authenticates original fixture identity, canonical header/body Merkle roots and complete rooted graph, levels/declared context; source explicitly skips PoW. This token is a historical complete-window proof under that precise custom profile only, never TN10 or live admission.

seal_archive requires both the selected parent's and target's complete retained DAA32/PMT27 lists. It independently re-derives sampled candidate iteration (selected parent then descending work/hash remainder, blue threshold 64, sample periods 2/10), exact eligible count, local sampled members, bounded highest-work/hash retained lists, eviction counts, expected DAA increment, sampled target and centered PMT arithmetic. It checks exact existing graph-derived windows and header bits/time; no completeness flags supplied by caller.

verify_claim checks an independently supplied proof pin, exact selected parent and full candidate record, source scope/identity, pruning marker, ordered original parent caches, ordered mergeset, local samples/non-DAA rows, entire retained lists **with all actual record fields**, expected DAA/bits/PMT, evictions and excluded minimum. It recomputes canonical KBWFA001 commitment bytes and compares the full byte sequence against the opaque proof. Same-length membership substitutions, swapped order, removed local sample, changed timestamps and wrong source pin fail.

Pinned source: [window manager](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/window.rs), [difficulty calculation](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/difficulty.rs), [centered PMT](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/past_median_time.rs), [original custom public integration archive](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04/testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth), [TN10 genesis](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/genesis.rs).

## Measured complete-window path from actual existing archive

| Original source row | DAA | Expected bits | PMT ms | Complete DAA/PMT | Local samples DAA/PMT | Evictions DAA/PMT |
|---|---:|---:|---:|---:|---:|---:|
| 283 | 280 | 504944860 | 1231006646650 | 32/27 | 1/1 | 1/1 |
| 320 | 318 | 505267398 | 1231006674770 | 32/27 | 2/0 | 2/0 |

- Row283 exact complete proof pin: 4ec3f33d7d9265b2243959a92b741bb6b0e83dbbc7f7869ebd30167323c092fc.
- Row320: 8fe098630e911124a3898c4a43dd98c659fc3843f5ebce78027140974f902203.
- Both original archive headers' actual measured proofs do **not** meet their declared target; the archive has explicit skip-PoW fixture semantics. They are never considered valid ordinary consensus headers. Native verifies the complete exact scoped membership proof, not current network acceptance.
- Genuine configured TN10 genesis-only proof pin: 296c8de068f95c44c816db490ef0cccd3341aea6dee73a4c8a8c5c35f6163a71.

## Real current candidate and capability refusal

assess_current requires an existing opaque VerifiedBundle and exact canonical input, confirms its genuine fixed declared-target PoW and declared current version/DAA. It explicitly measures missing direct predecessor authority (the actual test header has three direct predecessors, none in genuine genesis-only authority), current sampled capacity requirements 661/27, and absent activation, DAA/PMT cache and processing pruning history.

Actual captured current header 8fd74661768b785833da64364a6091a2415d3c925c97a544f0c88ee9e0a33860, DAA658139602 version2, genuine fixed declared-target proof passes. authorize_current refuses MissingCurrentPredecessorAuthority with the TN10 genesis-only token; it refuses WrongNetworkHistory with the complete custom archive token. No valid ordinary current authority is fabricated from standalone numeric fixtures, partial bundle, window digest, or arbitrary complete flags.

CurrentAdmission is a reserved opaque downstream capability, with no current successful issuer in this bounded implementation. It cannot be constructed by untrusted consumer code. A future genuine issuer must derive full accepted predecessor and activation history, canonical complete sampled windows, adopted processing pruning state, and complete current header checks; without that, callers cannot obtain the token. This is a fail-closed API boundary, not a claim that missing current-context validation has been solved.

## Verification

generate.py independently uses actual existing pinned public archive receipt and original gzip SHA, canonical BlockHash recomputation, exact source identity, Python integer sampled windows/retarget/PMT and canonical proof commitment. All generated test fixture sources and receipt are deterministic. Run run_tests.py with verified Blood 0.0.22 binary, vm or native (LLVM/clang19 native). Native runs full real 320-row replay and both full cache proof checks; VM tests the exact genesis and real current declared-target proof refusal, mutation and scope negatives.

The privacy lane runs four deliberate separate-package compile-negative checks: private issuer invocation, literal construction of CurrentAdmission, literal construction of FullWindowProof, and same-namespace impersonation in a different package. All must be refused; the consumer test package is generated only in a temporary workspace, not part of the production artifacts.

The package neither mines, searches nonce values, connects a node, signs, imports actual funds, publishes, or changes prior sources.

Final verification: Blood check/lint zero findings; VM 2/2; native 3/3; four separate-package authority-forgery compile attempts refused. Generated known archive pin, test fixtures and source receipt reproduce byte-for-byte.
