# Bounded pruning-proof canonical header, sealed context, DAA and MLS composition (TN10)

Offline composition of actual complete-header identity and declared-target PoW verification, reconstructed proof-level GHOSTDAG, independently calculated expected DAA score and bits from **externally authenticated complete context**, and pinned conditional MLS comparison. Mandatory explicit genesis/seal anchors on both sides; expected local defender proof/context pin is checked exactly. **No import method exists and every successful receipt sets import_allowed=false.** This is not full production pruning proof authentication, complete DAA history reconstruction, proof superiority authorized for adoption, network sync, storage update or mining.

## Pinned source and reused code

Rusty Kaspa v2.3.0 commit 2607c4629fe3eddad4e957247c6955358fc96e04:
- [TN10 params](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/params.rs), [BPS constants](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/bps.rs), [genesis](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/genesis.rs): configured TN genesis Hash32 f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370, bits 0x1e7fffff, genesis score/DAA zero; max block level 250, M=1000, K=124, max direct parents 16.
- [header hashing](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/hashing/header.rs), [PoW and actual block level](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/pow/src/lib.rs); [pruning level verification and MLS comparison](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/pruning_proof/validate.rs).
- [current sampled DAA window](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/window.rs), [difficulty](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/difficulty.rs), [header expected difficulty/DAA check](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/header_processor/pre_pow_validation.rs). Arithmetic and candidate module are current post-Crescendo TN10 only (activation DAA 88,657,000), with distinct exact direct-genesis parent branch; no mixed historical cache inference.

Copy unchanged original namespace sources from prior `pruning-proof-comparison` (compare, derive, structure, coloring, work, header, pow, target), source compare SHA-256 ea752af886b44c5b690d4ae2cca6dcd33577c88ef1692478ad37839a0d88137c, and `daa-consensus-check`:
- candidate.blood: c4de89116781a3a9f791e33e92a85eaf3400331db9232ba26753b682104e1f2e
- check.blood: e59792478dd72798a48843d4fc8f629f6e0ee246a25a29cf1b05fa1ef948a9da
- daa.blood: ef631a4a032213956136e4f5fe3170b844a26106f2e4d4775f6423098f626984
- Shared compact target decoder identical in both prior packages.

Prior independently generated fixed canonical header oracle helper copied unchanged to tools/header_oracle.py, SHA-256 2436e450f6de2a8de2b84ce99f57cc2ee84a9a178e3009e4424b0d9d65bb4dd1. No changes to previous package files in this task.

## Contract and supported scope

`pinned_tn10()` returns private exact current TN10 policy (max250, M1000, maxparents16, K124). `lab_tn10_level_zero(M,K)` explicitly selects **non-network** max-level-0 proof projection for independent synthetic tests, bounded M 1..64, K<=1024, same TN10 genesis and DAA arithmetic. Lab result carries lab_projection=true and cannot be interpreted as a full TN10 MLS proof. Full network 2M non-genesis proof sizes do not fit the earlier laboratory caps (128 proof rows/level, 16 canonical headers/side); unsupported large inputs reject, not relax protocol.

`authenticate_compare(defender: Option<Bundle>, challenger: Bundle, policy, defender_anchor: Option<TrustedAnchor>, challenger_anchor: Option<TrustedAnchor>) -> Result<AuthenticationReceipt,AuthError>`.

Bundle comprises complete canonical claimed headers, ordered proof level row lists, one sealed context per non-genesis complete header, and 24-byte BE relay blue work. No externally supplied GHOSTDAG-level score/colors/work accepted. The context provides current globally reconstructed blue score, selected parent `TrustedRecord`, other complete merge-set records, actual complete selected-parent difficulty cache. The caller must obtain such metadata and trusted seal reference from genuinely authenticated local/trusted consensus context, **never from unverified peer assertions**. This module does not reconstruct all out-of-proof ancestors/merge sets or validate the source that supplied cache records.

1. Require defender and explicit anchors for both sides. Canonical identity from supplied complete typed header bytes under BlockHash keyed BLAKE2b, declared-target PoW and actual level (exact hash-bound parentless genesis exemption), strict header metadata bounds. No proof generation/search or network. Derive exact metadata/parent identity pool, check proof bounds and compute previous KBPRF001 local proof fingerprint.
2. Verify trusted anchor **before using contextual records for arithmetic/comparison**. Genesis anchor permits only the actual canonical TN10 genesis, proof singleton at every policy level, no DAA contexts, relay work zero. Sealed anchor requires a 32-byte expected SHA-256 bundle pin from separately authenticated trusted source, matching exact computed content. The digest is not a signature, key, authorization or independent assertion of context truth. A peer can self-compute another digest; trusting that peer-supplied expected value would violate the required boundary.
3. Bind all records by raw canonical hash. One shared identity map seeded with both complete canonical header tables; every context record that matches a canonical header must match its work, score, DAA, timestamp and bits exactly. Any repeated external record hash across/between contexts must agree on those fields. Require unique context per supplied non-genesis header, unused/duplicate/missing context rejects. Check actual direct-parent list is nonduplicate, selected parent included, every other direct parent represented in non-selected merge records, selected parent greatest by global work/hash among direct parents, monotonic header/global work and selected-parent score, and contextual reconstructed global blue score equals canonical header's declaration. Reject self references, impossible work relationships and inconsistent context.
4. Independently calculate expected DAA score and bits using previous actual sampled candidate/cache and integer retarget code on sealed context, not a supplied expected-bits witness or header's bits as answer. Includes parent/window completeness guards, post-Crescendo-only context, non-DAA exclusions, sample and minimum exclusion, compact conversion, selected-parent fallback and exact genesis-parent branch. For actual configured genesis, expected DAA score zero/bits 0x1e7fffff from pinned config and hash identity. Failure, absent/invalid cache or either numeric mismatch returns error; no partial comparison.
5. Generate previous comparator's DAA witnesses from those **derived** expected bits, not from input bits unchecked. Reconstruct actual per-level GHOSTDAG and structure of both proof sides internally (previous module); bind exact defender proof reference and genesis. Compare source MLS rules including first decisive common level, saturating U192 work and permitted fallback. Context seal also binds claimed relay work, but actual relay-block/forward-chain validation still absent. Receipt contains computed comparison, exact two pins, derived DAA score/bits/window count/fallback audit rows, lab projection flag, and always-false import_allowed. No full proof adoption.
6. Avoid redundant compiled-VM PoW/DAA computation only when two sides have **field-for-field equal** canonical headers/claimed identities in identical policy, and DAA data all field-for-field equal if reusing expected DAA result. Validate both anchors and proof views separately. Same hash alone never authorizes reuse. This retains exact logic while keeping bounded VM allocation below its 64 MiB execution cap.

Bounds: each canonical side <=16 headers; previous metadata/pool/level/cap restrictions; each context max 247 non-selected merged records, parent cache max661; aggregate per-side DAA records <=8,192; canonical identities/digests fixed widths. DAA completion is explicit in externally sealed context, not proved via historical network retrieval. No post-prune cache generation or state transition.

### Exact bundle pin envelope

Local `KBAUT001` SHA-256 reference. All integer widths u64 LE except 1-byte booleans; each bytes field prefixed u64 byte length; exact sequence:
- magic 8 bytes; TN10 genesis hash; max level, M, parent cap, K; lab flag;
- prior canonical-metadata+proof KBPRF001 digest; 24-byte BE relay work;
- context count; each context in supplied order: header hash, reconstructed global blue score, complete-cache flag, selected parent record, merge count + records, cache count + records. Each record contains hash bytes, 24-byte BE work, blue score, DAA score, timestamp, bits (u64 encoding with u32 typed source).
- Hash all bytes with SHA-256. `bundle_pin` computes identifier after complete canonical header check and proof-input bound check, but does not authenticate context or assert DAA consistency. A separately supplied expected seal is required; order is part of identity. Exact comparison catches all context/proof/parameter/relay changes. This is a local scheme, not a Rust network message, cryptographic signature or source MLS proof hash.

## Evidence

**21/21 VM and 21/21 native tests passed**, compiler check clean, zero lint findings, deterministic generator --check passed. Blood 0.0.22, approved staged Clang/LLD 19.1.7, disabled verdict cache. Independent Python generator verifies canonical genesis and actual archived header identities, packs exact proof/context seal bytes with struct/SHA-256, and independently calculates DAA sample count, average/elapsed-time target adjustment and compact expected bits.

- Pinned canonical TN10 genesis at full 251 configured proof levels under genesis and exact sealed defender anchors. Source defender-genesis positive comparison is reproduced even identical genesis proofs; not a real proof superiority claim. Pinned genesis bundle seal f9d5a8fc97ba41b4f6c7b9bcc6e8bb179c89a5910f95e686ac59edafab12402e.
- **Deliberately synthetic sealed lab projection** (max level 0, M1, K1) of three canonical publicly archived Testnet-10 headers A/C/E at actual captured IDs 8fd74661768b..., c994f12f738e..., 2816b7f9ae7b.... Their complete canonical hashes and supplied-target PoW are genuinely checked. Their known parent edges form a cropped 3-row level-zero chain. The synthetic A external parent records and synthetic complete 150-entry equal-target sample cache are **not the actual historical TN10 window**; chosen as an independent lab oracle, with authenticated-anchor fixture digest supplied explicitly. C/E use actual captured selected parent metadata and archived other direct-parent records, synthetic empty complete caches for fallback exercises. Independent sampled oracle expects score/bits/window/fallback: A 658139602 / 503787339 / 151 / nonfallback (retarget with 4000ms sample intervals); C 658139604 / 503787339 / 0 / fallback; E 658139606 / 503787339 / 0 / fallback. Actual Blood DAA derives those numbers and validates the canonical declarations before comparing. Lab complete bundle seal 0f08ebc0e4329297067aaef417614aeebfbca77e3d560bc3c27e2d634f12291d.
- Both genesis-anchored and sealed-vs-sealed work comparisons pass conditional synthetic inputs; changing sealed relay by 123 gives exact work delta 123 at common tip, equal relay work is rejected as superior. All successful receipts import_allowed=false.
- Negative cases include missing base/anchor or wrong genesis shape, exact seal mismatch on relay or proof-row change, context missing/duplicate/complete-cache=false, independently calculated DAA score/expected bits mismatch even under recalculated synthetic seal, direct-parent record mismatch, known canonical parent metadata conflict, cross-side repeated external record contradiction, wrong canonical claim, fixed mutation of timestamp retaining original nonce with actual altered canonical hash but invalid PoW (no search). Cropped real archive cannot form pinned TN10 proof; even padding all 251 levels fails actual verified level constraints. No genuine archive's historical DAA authentication or live proof import claimed.
- Initial combined VM tests spent its 64 MiB byte budget before verdict; only exact identical-header/context work reuse eliminated redundant checks and each heavy boundary got its own test. No case refused/skipped in final verified run.

Next: independently reconstruct verified out-of-proof ancestors/cache and global GHOSTDAG from authenticated stored headers instead of seals; genuine multi-level proof sized for network M; validate claimed relay header/history/work, full expected-level parent and header contextual rules, cross-store proof import, pruning proof/state/UTXO commitments and atomic durable state. Existing codec never changes state.

Reproduce with pinned compiler/approved native toolchain:
~~~sh
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
export TMPDIR=/existing/writable/scratch/pruning-proof-authentication-temp
mkdir -p "$TMPDIR"
PYTHONDONTWRITEBYTECODE=1 python3 tools/generate_vectors.py --check
DB=$(mktemp -d "$TMPDIR/db.XXXXXXXX")
blood --db "$DB" check
blood --db "$DB" test --engine vm --timeout 120
blood --db "$DB" test --engine native --timeout 120
blood --db "$DB" lint
~~~

## Cross-package visibility hardening

Raw `Prepared` construction/reuse, anchor check, seeded identity map and DAA
audit are explicitly `priv fn` (unmarked Blood `fn` is callable by qualified
external consumers). Only public validated `bundle_pin` and
`authenticate_compare` remain the intended top-level proof paths. The returned
receipt is still advisory, not a live adoption capability. Source SHA256
`07d5d7a3477a212ee277583adda7a9900a5ea3cefaa7a9d1af5cfc4adc5502f9`.
Separate-package denial of both raw prepared construction and reuse, and full
21/21 VM + 21/21 native revalidation with check/lint0, verified in
`../archive-pruning-finality-authority/prior_privacy_audit.py`.
