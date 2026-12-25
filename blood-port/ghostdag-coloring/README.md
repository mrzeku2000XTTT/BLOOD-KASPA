# Ordinary level-0 GHOSTDAG coloring — bounded offline Blood v0.9 lab

**Actual coloring**, not expected-output substitution. Given a complete finite DAG of already-known direct-parent relationships, unique 32-byte raw hash keys, exact positive unsigned 192-bit own-work values and K, compute its GHOSTDAG selected parents, ordered merge-set blue/red lists, blue scores and cumulative blue work.

This is a bounded relational/algorithm compatibility step. It is neither a complete consensus engine nor an operational node. It works on an ancestor-complete topological table; not an incremental production reachability index, storage/pruning protocol, arbitrary network acceptance or higher-level GHOSTDAG.

## Pinned reference

Rusty Kaspa v2.3.0 archive pin 2607c4629fe3eddad4e957247c6955358fc96e04.

- [GHOSTDAG level-0 protocol](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/ghostdag/protocol.rs): selected parent by blue work/hash, ordered candidates, both K-cluster constraints, selected parent's score/work plus newly blue blocks' own work.
- [Merge-set membership](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/ghostdag/mergeset.rs), [ordering](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/ghostdag/ordering.rs), [GhostdagData](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/model/stores/ghostdag.rs).
- [Fixture harness](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/testing/integration/src/consensus_integration_tests.rs) and original six DAG JSONs in the archive at testing/integration/testdata/dags/dag0.json through dag5.json. Fixture source data is not duplicated into implementation.

## Interface / rules

color_dag(keys: [BlockKey], offsets: [u64], edges: [u64], k: u64) -> Option<Vec<Coloring>>.

keys[i] supplies hash (32 raw bytes, canonical lexicographic tie-break) and own_work_le (24 LE bytes). Parent row IDs are edges[offsets[i]..offsets[i+1]]. Row 0 is the sole genesis, zero cumulative work/score, selected=n sentinel, empty merge set. Genesis own work is positive and is counted when a descendant admits it. All other rows must have at least one distinct direct parent strictly before that row. Parents must be mutually unrelated (antichain). Duplicate hash identities, missing/related/self/forward/unknown/duplicate edges, malformed offsets/lengths, zero own work, overflowing cumulative work return None, not wrapped or approximated values. Reserved origin/network validation is intentionally outside this synthetic-domain interface.

**The implemented algorithm:**

1. Compute exact inclusive ancestry for all rows. For new row select the maximal previous cumulative blue work and, on equality, maximal raw hash.
2. Its candidate membership is the new row's past excluding the selected parent's inclusive past; sort candidates by increasing cumulative blue work then raw hash.
3. Inherit the selected parent's full blue past, add selected to the blue context. For each candidate in order, first apply the upstream maximum merge-set-blue-list length K+1 (includes selected). Determine the anticone of candidate with respect to the current blue context. A candidate is allowed only if its own anticone count is ≤K **and every existing affected blue peer would remain ≤K**. Otherwise classify red, leaving blue state unchanged.
4. On acceptance, add candidate to the context, update its and each peer's exact anticone counts, and append to blue list. Record reds in candidate iteration order. Blue score = selected parent's score + new blue list length, and cumulative work = selected parent's prior work plus the own works of every newly listed blue (including selected; excluding the new block itself). Work addition is checked byte-by-byte over all 192 bits; no score-as-work substitution. Full blue-context cardinality cross-checks score and all blue anticone counts remain ≤K.

This is a deliberate complete-graph alternative to Rust's selected-parent chain pruning/lookup optimization. With positive own work, each child's cumulative work strictly exceeds its parents'; sorted candidates are therefore past-to-future, inherited peers cannot be future of a candidate outside selected parent's past, and the direct all-affected-peer condition matches the source's level-0 K-cluster condition. At each accepted insertion, the complete-context representation tracks inherited and new blue peers without relying on a sparse lazy chain map. Explicitly not a claim of full upstream optimized implementation or proof beyond the tested scope.

Resource cap: MAX_LAB_VERTICES=128 (including genesis), MAX_LAB_K=1024; not consensus constants. Complete metadata checked before allocation; offsets must be n+1 and edges ≤n². Matrices O(n²), straightforward worst-case O(n³) vertex/edge/peer scans plus small candidate sorts; verified at cap with a chain, not suitable for unbounded chain import. Input decode/allocation before this function must independently be bounded. No host effects. No duplicate stores, real transactions, keys, network access or funds.

## Why the fixture work is exactly 1539502703, not assumed equal to score

The pinned Rust ghostdag_test uses MAINNET params and overrides fixture genesis hash and K, and raises minimum difficulty window to the configured difficulty window. MAINNET uses the sampled window size ceil(2641 / 4)=661 (consensus/core/src/config/constants.rs and params.rs). The largest fixture has 31 vertices including genesis, so **all fixture windows remain below minimum adjustment size**. TestConsensus::build_header_with_parents calls the window manager to set bits; below minimum, DifficultyManager::calculate_difficulty_bits returns genesis bits if selected is genesis, otherwise the selected parent's header bits. Thus by induction all fixture headers use the exact genesis compact target bits 486722099 = 0x1d02ca33 (consensus/core/src/config/genesis.rs). Pinned ordinary GHOSTDAG level_work=0; block contribution is calc_work(bits). With exponent 29 and unsigned mantissa 182835, target = 182835 << 208 and floor(2^256/(target+1)) = **1,539,502,703 = 0x5bc2f26f**. See consensus/src/processes/difficulty.rs and consensus/src/consensus/test_consensus.rs.

The Blood fixture helper calculates the quotient via pinned std.bigint (not using stored test answers), converts to 24 LE bytes and supplies each row's positive own work. An independent Python/int-derived constant × each original expected score gives the expected cumulative-work bytes in test assertions. JSON has no expected cumulative work field: this is the exact consequence of the proven constant-work fixture regime, not an invented upstream fixture field. General API supports variable supplied work; separate weighted tests verify high limbs and work-vs-score selections. It does not calculate DAA for non-fixture histories or verify PoW.

## Evidence and reproduction

Final pinned Blood 0.0.22 with verdict cache disabled, native Clang 19.1.7:
- Typecheck clean; **37/37 VM and 37/37 native tests passed**, zero lint findings.
- Six original fixtures, **84 non-genesis blocks + six genesis records**. Every block compares selected parent, exact ordered blue and red arrays, blue score and derived exact cumulative Uint192 work. Original JSON expected results do not influence input keys/topology. Input IDs use exact textual UTF-8 zero-padding, as Rust test helper does, not a hash of the name. Generator marks each source file SHA-256 and checks regeneration.
- One separate exact fixture-work test. Six handwritten test groups: peer saturation where candidate's own anticone still fits, weighted work beats larger score, full-width carry and ties, Uint192 overflow rejection, invalid topology/related/duplicate parents, invalid key/work inputs and 128/129 vertex boundary.
- 24 deterministic independent weighted/uniform-work DAGs with K=0/1/2/3/4/8 (264 non-genesis +24 genesis), each comparing all five output fields. Python oracle uses direct ancestor sets, Python integer weights, raw-byte hashes, and recomputes the whole tentative K-cluster all-pairs condition rather than the Blood implementation's incremental flattened counts. Independent synthetic oracle, not compiled Rust differential.
- No outputs are claimed from running historical upstream Rust here, no chain replay, no full header hash/PoW/header rules, no real transaction/UTXO rules, no pruned/higher-level or trusted block validation, no external network activity.

From this directory with recovered approved compiler and native toolchain:

~~~sh
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
python3 tools/generate_fixtures.py --check
python3 tools/generate_weighted_oracle.py --check
DB=$(mktemp -d)
blood --db "$DB" check
blood --db "$DB" test --engine vm
blood --db "$DB" test --engine native
blood --db "$DB" lint
~~~

Next: compiled pinned Rust comparison on varied-work DAGs; scalable and incremental reachability/selected-chain context contracts; full header rules/DAA/PoW; durable staging with validated consensus inputs; independent offline full chain/status/UTXO replay before any network integration. This package's complete-table semantics and hard lab limits must not be silently used to reject otherwise valid network histories.
