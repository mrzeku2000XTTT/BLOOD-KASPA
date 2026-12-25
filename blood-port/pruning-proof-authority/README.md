# Bounded pruning-proof authority and candidate evaluation

An offline integration of the prior canonical-header/PoW, independently derived DAA, GHOSTDAG-level reconstruction and conditional MLS comparison with a separately pinned, locally verified **state/ancestry authority**. A content pin for the candidate's own DAA claims is no longer sufficient: exact merge-set/filter membership, independently pinned ancestor cache, current resulting cache, direct and applicable higher-parent ancestry, and relay work/selected-chain relationships must agree with the external authority graph. The comparison candidate and adoption are explicitly separated. **No adoption/import/state write exists; adoption_allowed and import_allowed are always false.**

## Reference and source lineage

Rusty Kaspa v2.3.0 commit 2607c4629fe3eddad4e957247c6955358fc96e04:
- [GHOSTDAG mergeset without selected parent](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/ghostdag/mergeset.rs): known parents' past minus selected-parent inclusive past. SHA-256 6941d3147bfd93f170e3da8e4aa0d12ada048482e609e325f5ab7c2b38314173.
- [ProofContext and MLS comparison](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/pruning_proof/validate.rs): per-level reconstructed GHOSTDAG, selected tips and upper depth anchors, common-ancestor/2M work rules; claimed relay blue work must eventually be verified. SHA-256 b63bb0528b6288a02bb45a51d6153bca76abcb511ffce157c749882d7578ca3f.
- [Pre-PoW header DAA check](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/header_processor/pre_pow_validation.rs): expected difficulty and DAA separately derived from current consensus context. SHA-256 eb7fff5ab623244161ccb68ef9b4e3c67d6900c7dc2607e39ea667ffc3c04.
- [Window manager](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/window.rs), [difficulty arithmetic](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/difficulty.rs), [parents-at-level](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/parents_builder.rs).
- Previous `pruning-proof-authentication` sources copied unchanged except local `auth.blood` adds one read-only DAA audit field (actual resulting ordered window IDs, filled from already computed DAA check; genesis empty). Original auth.blood hash 427dbd057d6db5e5bdebd8970e1aa2bfe5c2bc10666b97ec83039c1aab64c634; new local copy hash 0406571ea150b6ab0ee5fec02f7af3a4ce1b816b6a7c8fed370308ea46988177. Other canonical/PoW, GHOSTDAG, proof structure, work/DAA and conditional MLS code reused byte-for-byte. No previous directory modified.
- New authority seal/relay gate/adoption status are conservative lab boundaries, not a claim the source network protocol uses this authority envelope or requires precisely these extra conditions.

## Concrete previously missing guarantee

A correctly re-sealed context may omit a true but below-threshold **non-DAA merge-set member**, leaving expected DAA number and target unchanged. The old seal-only comparison cannot detect that omission from numerical DAA outcome. A sample-window member can likewise be omitted while the fallback target remains unchanged. The new authority holds an independently trusted graph and exact cache references, so it determines required merge-set membership irrespective of DAA eligibility. It also binds relay work to an actual retained row and verifies relation to pruning point, instead of accepting an arbitrary relay-work claim inside a bundle seal.

## API and trust boundary

Use the previous `pinned_tn10()` exact network configuration or explicitly lab-only `lab_tn10_level_zero(M,K)` projection. Same prior caps (<=16 complete canonical headers/side, <=128 per proof level, <=256 levels, <=2,048 occurrences, header hash/parent refs bounded, current TN10 DAA arithmetic only). Do not use lab policy as pinned-network validation.

`AuthorityInput { rows: Vec<AuthorityRow>, defender_relay, challenger_relay }` contains:
- Each authority row's raw hash-bound *trusted* record (hash32, Uint192 global blue work BE, global blue/DAA score, timestamp and bits), topologically ordered retained reachability relation parents, `exact_header_parents` marker, ordered cache row IDs, `cache_complete` marker. First row is authority's boundary/checkpoint (no parents), every subsequent row must be connected by known earlier parents. No duplicate identities, no self/forward or related parent pair, strictly increasing global work, selected parent's score below child. Known parent maximum global work then raw hash reconstructs selected parent. Retained relation graph may represent compressed ancestral relations above a sealed checkpoint; `exact_header_parents=false` for such historical rows cannot stand in for canonical proof header direct-parent lists. Complete retained ancestry is an external attestation, not magically derived history below boundary.
- Independent externally trusted expected SHA-256 of **exact** authority image via `authority_pin`: 8-byte KBAUTH02, u64 LE row count and relay row IDs, then each row's length-delimited hash/work and u64 LE score/DAA/time/bits, 1-byte exact-parent/cache-complete flags, length-delimited u64 LE parent and cache row arrays. Distinct 256-row/4,096-edge/8,192-cache-reference local caps, each cache at most661. Before trusting claimed expected pin, caller must authenticate the local/external authority itself. A peer-supplied freshly calculated pin is not trust or signature verification. No externally authenticated issuer keys or hardware trust root are implemented. The private verified object recomputes closure and selected chain; each cache entry must be a distinct earlier **strict DAG ancestor** of its row (not necessarily selected-chain member), and incomplete caches must be empty.
- `validate_candidate(authority:Option<AuthorityInput>, expected_pin:Option<Vec<u8>>, defender:Option<Bundle>, challenger:Bundle, policy, defender_anchor, challenger_anchor) -> Result<CandidateReceipt,AuthorityError>`. Fails closed missing authority/pin/local defender. Validate authority exact expected pin and structural relation/ancestor invariants. The previous per-side mandatory genesis anchor or independent externally trusted proof/context seal remains required too; this is an extra independently sourced state boundary, not a replacement for canonical identity/PoW checks.

For every supplied complete proof header on each side:
1. Match exact authority hash and all relevant canonical header fields, require `exact_header_parents` and exact direct-parent set known in authority. For every expanded indirect parent at a processed policy level, require known authority strict DAG ancestor; absent explicit levels use configured genesis fallback, whose ancestor must also be retained. The lab max-level-0 scope intentionally does not validate nonprocessed higher parent ancestry; pinned network projection does. Any malformed/incomplete/unknown context rejects.
2. For nongenes header, exactly one matching DAA context, selected parent and reconstructed global blue score match verified authority. Compute expected other merge members by **full retained DAG past minus selected parent's inclusive past, excluding header itself**; require exact distinct set equality and metadata match with provided records, including non-DAA/reds and external context rows. Parent cache rows match separately pinned authority selected-parent cache exactly (order immaterial to membership; no duplicates), and each selected cache must be complete. Current header cache must be pinned complete too. Verify resulting actual DAA output's window IDs against its pinned cache after arithmetic; this is more than checking the same numeric target/score.
3. Defender and challenger relay work in sealed proof bundles must exactly equal their respective authority-selected relay record's global work. Their pruning-point hash must be a DAG ancestor **and** selected-chain ancestor (inclusive) of relay in verified authority. Selected-chain condition intentionally conservative supported subset: offchain but high-work relay is not accepted. Local defender relay identity and challenger relay record are externally attested state, not automatically chosen network sink, and an external relay record's canonical PoW/header/DAA is not proved unless separately supplied/validated in canonical proof headers.
4. Call previous `authenticate_compare`: canonical complete header hash/self-declared-target proof, actual block levels, independently derive current DAA score/bits from sealed/now authority-checked context, verify expected declarations, reconstruct per-level GHOSTDAG and structure, do pinned conditional MLS work comparison. Check every derived header DAA window ID set against pinned authority current-header cache. No raw DAA target result accepted without actual arithmetic. The retained authority does not independently reconstruct historical cache sampling **before** its boundary or authenticate issuer credentials/actual outside-proof relay consensus; those are still trust requirements.

### Candidate and adoption separation

Candidate receipt contains previous comparison/actual DAA auditable metadata, exact authority pin, relay hashes, count of checked nongenes contexts, and separate `AdoptionStatus`: CandidateNotSuperior, LabOnly, or AwaitFullConsensusImport. `adoption_review` reports status only. No input can enable adoption; always-false flags and lack of any mutation/UTXO/header-store/network API mean even a positive pinned-genesis exception is not proof import or approval. AwaitFullConsensusImport is a blocked state, not a command. A genuine production proof requires authenticated consensus snapshots, independently constructed actual caches with current DAA and expected target, validated relay headers/future work, full network proof sizes and durable atomic import/pruning/UTXO checks.

## Executed verification

**17/17 VM and 17/17 native tests passed**, check and lint clean, deterministic generator --check passed. Blood 0.0.22, approved staged Clang/LLD 19.1.7, no verdict cache. Independent Python packs exact authority/seal bytes using struct/SHA256, rebuilds retained graph closure from parent lists, confirms actual selected parent and exact mergeset/cache subset, computes DAA using prior independent candidate/target oracle. No network funds, IBD, node, mining or import.

- Pinned **actual canonical TN10 genesis** candidate with all 251 levels, local genesis anchors, independent one-row external authority seal 43014705ea68174737dc986e4c9ec13b7222013c5167c599f6263523f6003a33. Source genesis exception returns positive work comparison, yet adoption blocked.
- **Synthetic independently sealed lab authority projection** of actual publicly archived canonical Testnet-10 headers A/C/E (fixed hashes 8fd74661768b..., c994f12f738e..., 2816b7f9ae7b...). Three canonical headers pass actual PoW/hash. 15 authority rows: genuine genesis, three synthetic cache ancestors, synthetic outside-proof parent graph, archived A/B/C/D/E metadata, synthetic descendant/unrelated relays. B/D canonical header metadata is from public archive but those are outside supplied proof; their role and all synthetic graph/cache/relay records explicitly externally attested test-only, not actual historical state. Authority seal 76a5e2b5145ab02532e2012e9c6e288f47a4a4761a1975a753eecfa8cb2c2456. C requires both B and Q (Q is low-score non-DAA), exact cache after A/C/E retains four sample IDs. Independent DAA oracle computes exact scores 658139602/658139604/658139606 and compact bits 503787339 for all three (fallback due 4-row sample). Both sides are independently bound and rederived; relay descendant's externally pinned actual supplied work difference +123 yields superior conditional comparison; equal relay work inferior; six non-gen contexts checked; lab never eligible for adoption.
- Executed **differential** test: prior seal-only authentication returns superior for freshly re-sealed C context missing Q, because Q is non-DAA and the expected score/bits remain unchanged. New independent ancestry authority rejects that exact false context. Other freshly re-sealed false contexts: missing cache sample (numeric fallback could agree), altered record timestamp, wrong selected parent, altered relay work. Trusted authority pin with invalid cache includes future or older unrelated row, self/forward parent, canonical parent list non-exact marker, wrong header timestamp, and derived resulting window discrepancy all fail closed. Higher-level ancestry missing from archived projection under pinned policy refused, and higher-work unrelated relay or DAG-descendant-only relay off selected chain refused. Missing/wrong authority pin/anchor gate tested. 
- Test suite compares candidate and adoption as separate outcomes. No real historical TN10 cache/relay or live MLS proof acquisition; synthetic lab contexts cannot be treated as network attestation, no authenticated authority issuer signature verification.

Reproduce with pinned compiler/toolchain:
~~~sh
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
export TMPDIR=/existing/writable/scratch/reachability-authority-temp
mkdir -p "$TMPDIR"
PYTHONDONTWRITEBYTECODE=1 python3 tools/generate_vectors.py --check
DB=$(mktemp -d "$TMPDIR/db.XXXXXXXX")
blood --db "$DB" check
blood --db "$DB" test --engine vm --timeout 120
blood --db "$DB" test --engine native --timeout 120
blood --db "$DB" lint
~~~

## Cross-package visibility hardening

The original construction hashes in the source-reuse description above are
historical. Both auth variants now mark raw prepared construction/reuse,
anchor/identity-map/audit internals explicitly `priv fn`. The local authority
struct's proof state fields and raw external authority, relation, and cached
context validators are explicitly private as well. Public advisory reports
still cannot authorize import. Current hardened auth.blood SHA256
`29d0d7b39bd59a508b68a48e001c986cbe9502856194370c152572b7b8dd65ce`;
authority.blood SHA256
`107402c7f12cf46b972a0234bb56c9112700eaab4c970b14e69833fb25bb30fa`.
Separate-package raw prepared/reuse/authority calls refused, full 17/17 VM +
17/17 native revalidation, check/lint0. See
`../archive-pruning-finality-authority/prior_privacy_audit.py`.
