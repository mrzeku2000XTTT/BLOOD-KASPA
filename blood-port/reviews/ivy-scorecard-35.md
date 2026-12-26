# Ivy — 35/100 Rust-to-Blood scorecard (2026-12-26)

**Status: retrospective engineering-weighted estimate, submitted for independent architect review. Not a certified completion percentage.** It is Ivy's local evidence register at the point the 35 milestone was reported, not a combined score for the other agents' independently advancing main branch. It is not "35 of 100 Rust crates translated" and not 35 completed production features.

## 1. Reference, denominator and calculation

- Exact upstream reference: [Rusty Kaspa v2.3.0, 2607c4629fe3eddad4e957247c6955358fc96e04](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04).
- Separate experimental TN14 target: [e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff](https://github.com/kaspanet/rusty-kaspa/tree/e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff). Not included in the 35-point TN10-first score.
- Blood compiler used in the recorded native/VM evidence: 0.0.22, native LLVM/Clang19 on Linux. Rust is an independent reference/test peer, not a shipped runtime wrapper.
- Mechanical source inventory: 67 explicit workspace members; 71 tracked Cargo manifests including the root and extra packages. [Published inventory](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/818eb9649cc0dc71d8e9050e855743b766375039/blood-port/parity-register/rusty-kaspa-v2.3.0-inventory.json). Every inventory entry was marked not-yet-certified-complete. Manifest and test counts are *not* the denominator.
- Denominator: 100 weighted capability points from the [previously published 26/100 parity register](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/818eb9649cc0dc71d8e9050e855743b766375039/blood-port/parity-register/README.md). Full credit requires an independently running compatible Blood implementation of the pinned release, end-to-end tests and auditable operational/release/security readiness. Partial points were judgment calls on integrated capability evidence, not a measurement derived mechanically from lines, file counts, or number of passing tests.

| Capability area | Weight | Allocated at 35 | Unallocated |
|---|---:|---:|---:|
| Fundamental codecs, math, crypto, network profiles | 15 | 5 | 10 |
| Consensus, DAG, transaction/rule/commitment validation | 25 | 11 | 14 |
| Durable state, pruning and recovery | 15 | 8 | 7 |
| P2P, IBD, peer management and relay | 15 | 10 | 5 |
| RPC, notifications, indexing and client interfaces | 10 | 1 | 9 |
| Wallet, mining interfaces, CLI and services | 10 | 0 | 10 |
| Release parity, performance, security and operations | 10 | 0 | 10 |
| Total | 100 | 35 | 65 |

Calculation: 5 + 11 + 8 + 10 + 1 + 0 + 0 = 35; 100 - 35 = 65. The original rubric has seven weighted areas, not a pre-existing list of 100 individually numbered acceptance tests. Sections 2–3 reconstruct the point allocation and evidence; Section 5 breaks the outstanding weight into a proposed explicit 65-point checklist for dot to review. An independent scorecard using different weights may legitimately assign a different value. No point should be treated as an independently certified completed feature merely because it contributes to this estimate.

## 2. Evidence levels and what they mean

| Level | Definition | State at this checkpoint |
|---|---|---|
| Translated source (T) | Blood implementation exists; inspect exact upstream behavior and source. | Many modules exist; no whole-repository translation percentage measured. |
| Unit tests (U) | Blood runs scoped fixtures using VM or native compiler; record separately. | Numerous tests; not a substitute for upstream parity. |
| Upstream parity (R) | Actual pinned Rust methods, original canonical fixtures, or independent oracle match documented results. | Many scoped positive and refusal paths; not every active protocol rule. |
| Integrated native behavior (I) | Real Blood executable exercises multiple components and verifies actual wire or persisted data; separate from a test harness. | Scoped native isolated wire and historical archival states with independent runtime/cold checks. |
| Live sync (L) | Independently obtain and validate actual current non-genesis Testnet 10 history/proof, establish authorized current state, reach a valid live tip, reconnect and recover. | **Not demonstrated.** Historical Custom450 skip-PoW data, captured current observations, configured-genesis proofs and isolated reference traffic do not satisfy this condition. |
| Production readiness (P) | Independent security review, interoperability/soak/fuzz, supported release and resource/operations evidence. | **Not demonstrated; 0/10.** No production node, wallet, mining or real funds claim. |

Earlier test-only tKAS transfer used a Blood-built unsigned transaction but official SDK signer and external standard node. That is interoperability evidence, not a complete Blood wallet/node, and earns no separate wallet weight. TN14 partial proofs are separate. A current header hash or source pin never establishes current authority. All historical/private evidence below retains false current admission/import/sync flags.

## 3. Awarded weight and source mapping

### Prior 15-point baseline — limitation of historical documentation

The initial 15/100 conversation estimate did not enumerate fifteen independent completed requirements. The following baseline allocation is reconstructed from the recovered 19-point register (5/4/3/6/1/0/0, SHA-256 f5f7acf344ab43a793a35df9196325e9ece39322585306973f41d99c88dfe102) and the published 26-point register (5/5/6/9/1/0/0), assuming milestones 16–19 each added one P2P point: fundamentals 5, consensus 4, durable 3, P2P 2, RPC 1. The groups below are **representative evidence supporting partial category credit**, not claims that every item within a group is complete. If contemporaneous point-by-point proof is required, the baseline cannot be retroactively represented as fifteen certified items.

Public baseline paths are relative to blood-port at the last published Ivy development checkpoint [818eb9649cc0dc71d8e9050e855743b766375039](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/tree/818eb9649cc0dc71d8e9050e855743b766375039). Representative early source and verification receipts were independently fetched at actual commit 0c2d25787e522d5cbc91ead7e1ac84a8f5b11b94 as well (see appendix). Package receipts and source provide exact, separately scoped test evidence. Later example receipts at 26 support the category, not a claim those exact later tests already ran at 15.

| Reconstructed group | Credit | Pinned Rust feature/source | Corresponding Blood package/source | Actual evidence / boundary |
|---|---:|---|---|---|
| F01–F05, basic canonical protocol types/crypto/math | 5 | consensus/core/src/header.rs, consensus/core/src/hashing/, consensus/core/src/tx.rs, crypto/hashes/src/hashers.rs, consensus/pow/src/, math/src/, crypto/addresses/src/ | consensus-header/header.blood; consensus-hash/hash.blood; block-work/work.blood; pow-validation/pow.blood, target.blood; transaction-codec/; wallet/ | Header serialization VM11/11; hash VM17/17 independent BLAKE2b/known genesis; block work VM86/86; 5 genuine archived TN10 canonical header/PoW controls. Address codec matched 20 SDK vectors. Some modules tested only VM; no full cryptographic audit, arbitrary proof or complete activation coverage. |
| C01–C04, partial consensus primitives and archived contexts | 4 | consensus/src/processes/ghostdag/{protocol,ordering,mergeset}.rs; reachability/{tree,interval,inquirer}.rs; window.rs; consensus/core/src/mass/mod.rs; crypto/txscript/src/lib.rs | ghostdag-coloring/coloring.blood; dag-reachability-lab/reachability.blood; header-consensus-pipeline/pipeline.blood; transaction-validation/; historical-transaction-acceptance/; sequence-commit/ | 28-source-row, 400 Rust-vs-Blood ancestry queries, 34/34 each VM/native; header pipeline 15/15 VM/native dev/release, 5 actual headers correctly stop at missing ancestry. Historical transaction and sequence modules source-pinned. Not current independently accepted consensus, no complete active-script proof. |
| D01–D03, archival storage and recovery | 3 | consensus/src/model/stores/{utxo_set,utxo_diffs,selected_chain}.rs; database/src/{writer,access,cache}.rs | storage-journal/{journal,disk}.blood; utxo-persistence/{codec,fs}.blood; archive-indexed-persistent-state/{disk,index}.blood; archive-persistent-chain-index/ | Early archive-sharded-state receipt VM2/native4,422/1073 archived rows and explicit crash-boundary model; early storage-state-lab 64 VM/native compiled Rust score-index layout cases. Later indexed state verified actual typed state, 2/2 VM and 3/3 native, 6,820 rows, 4 generations/256 independent shard-image hashes; real isolated process kill after partial stage then two restarts. Scope archival, not physical power-loss/current DB. |
| P01–P02, protocol framing/peer negotiation | 2 | protocol/p2p/proto/{messages,p2p}.proto; protocol/p2p/src/handshake.rs; protocol/flows/src/flow_context.rs | peer-handshake/{exchange,policy,wire}.blood; p2p-codec/keepalive.blood; peer-message-stream/; peer-grpc-independent-loopback/ | Exact protobuf schema and bounded handshake transcripts, separate verified isolated peer transport. Offline synthetic transcript not full live peer negotiation; local loopback not public sync. |
| R01, narrow native RPC interoperability | 1 | rpc/core/src/api/rpc.rs; rpc/grpc/core/src/; rpc/grpc/server/src/ | node-grpc-readonly-loopback/app/; node-rpc-genesis-parity/app/; tn10-wallet-index-rpc/ | 3 actual Rust genesis responses exact plus 11 prior Blood responses unchanged, isolated HTTP/2 gRPC and protobuf comparison. Not complete RPC/wRPC/current index/notifications. |

### Explicit local milestone increases, 16 through 35

Each increase below was one partial capability point, allocated to the indicated category. T/U/R/I are evidence levels, not an automatic score formula. Published dev branch evidence through 26 can be independently browsed in the linked package directories. Later local packages are identified by logical package name, exact manifest hash and actual staged Blood file names; they **are not yet published in that branch**. Their publication and main integration are separate. The architect should independently verify their receipts against source rather than assuming a hash alone establishes behavior.

| Score + credit | Pinned Rust source region | Blood paths / evidence package | Actual integrated evidence and limitations |
|---|---|---|---|
| 16 P03 | protocol/flows/src/ibd/proof.rs; consensus/src/processes/pruning_proof/mod.rs | blood-port/next-tn10-native-loopback-proof-client/loopback_progression.blood, verified-official-reference.json; next-tn10-public-proof-transport-regression/ | Actual isolated official peer configured-genesis 251-level proof via native transport; 27 independent bounded transport checks. No current proof. |
| 17 P04 | protocol/flows/src/ibd/trusted_data.rs; proof.rs | blood-port/next-tn10-native-trusted-progression/trusted_progression.blood, verified-reference.json; next-tn10-trusted-native-regression/ | 16 integrated transport checks, actual same-connection official genesis trusted-history/refusal plus separate controlled stream. No complete current metadata. |
| 18 P05 | protocol/flows/src/ibd/{negotiate,streams,flow}.rs; consensus/core/src/header.rs | blood-port/next-tn10-native-header-progression/{header_progression,archive_range_review,header_reference}.blood; next-tn10-ibd-header-regression/ | 31 integrated native checks, actual empty equal-genesis range, independent reconstructed three-original-header range with PoW and parent/DAA/work context. No current range authority. |
| 19 P06 | protocol/flows/src/ibd/flow.rs; consensus/core/src/tx.rs | blood-port/next-tn10-native-body-progression/{body_progression,body_reference,archive_body_review}.blood; next-tn10-ibd-body-regression/ | 36 integrated native checks, official configured-genesis full/split bodies plus historical source exact transaction identities/root. No accepted current block. |
| 20 P07 | protocol/flows/src/ibd/flow.rs; consensus/src/consensus/mod.rs | blood-port/next-tn10-native-postbody-progression/postbody_progression.blood, independent-postbody-receipt.json; next-tn10-postbody-generation-gate/VERIFICATION-RECOVERED.json | Actual recovered same-session full/split and missing-list lifecycle, 20 integrated plus 20 generation audit. 70/29 prior files regenerated and protected. No completed live IBD. |
| 21 P08 | protocol/flows/src/v10/blockrelay/; protocol/p2p/proto/p2p.proto | blood-port/next-tn10-native-relay-progression/relay_progression.blood, independent-relay-receipt.json | Actual isolated reference known-genesis Block2 request/reply, separate reconstructed relay/locator and 42 integrated controls. No current orphan admission. |
| 22 D04 | protocol/flows/src/v10/blockrelay/; database/src/{writer,access}.rs | blood-port/next-tn10-native-relay-dependency-integration/dependency_review.blood, independent-dependency-receipt.json | 46 actual integrated controls, archive dependency dedup, two scope generations and cold diagnostic journal, no current orphan insertion. |
| 23 P09 | protocol/flows/src/v10/txrelay/; consensus/core/src/tx.rs | blood-port/next-tn10-native-tx-relay-progression/VERIFICATION.md | 60 offline and 8 isolated/preflight checks, actual same-stream NotFound and prior signed archive canonical transaction. No live mempool authorization. |
| 24 D05 | mining/src/mempool/; protocol/flows/src/v10/txrelay/; database/src/ | blood-port/next-tn10-native-mempool-revalidation/VERIFICATION.md; next-tn10-tx-peer-cold-replay-regression/ | 55 revalidation +38 cold cases, retained exact archived multi-owner request state and reported-only RBF checks. No actual current conflict replacement. |
| 25 C05 | consensus/src/consensus/mod.rs; consensus/core/src/tx.rs; consensus/seq-commit/src/ | blood-port/next-tn10-native-archive-admission/VERIFICATION.md; next-tn10-archive-admission-storage/ | 31 logical +34 cold, original Custom450 accepted-past 1158→1164 UTXOs, 5 original public signatures, 4 removals/10 additions, accepted-past vs child's own transaction. Original archive skips PoW; not current full headers/chain. |
| 26 D06 | consensus/src/model/stores/selected_chain.rs; utxo_diffs.rs; database/src/writer.rs | blood-port/next-tn10-native-archive-reorg/VERIFICATION.md; next-tn10-archive-sibling-reorg-storage/ | 31 logical +38 physical, original siblings692→691, equal1164 root but distinct selected index, one combined pointer and cold exact state. Source authenticated historically only; no live notify. |
| 27 C06 | consensus/src/model/stores/{utxo_diffs,selected_chain}.rs; consensus/src/consensus/mod.rs; consensus/seq-commit/src/ | Local candidate next-tn10-native-archive-nonzero-reorg/{nonzero_command,nonzero_progression,nonzero_reader}.blood; next-tn10-archive-nonzero-reorg-storage/nonzero_storage.blood | 20 logical +42 cold, original sibling→695 nonzero archive reorg,1164→1172, 4 removals/12 additions, exact selected path. Current99 unchanged. |
| 28 C07 | consensus/src/processes/window.rs; difficulty.rs; past_median_time.rs; consensus/core/src/header.rs | Local next-tn10-native-archive-header-processing/header_processing_command.blood; next-tn10-header-processing-qualification695/ | 21 actual logical +5 prior regressions; full 696 original archived source rows, 4821 ordered parent levels,1390 DAA/PMT cold windows and 4 cache restores. Original header-first measured source with skip PoW; not current full validation. |
| 29 D07 | consensus/src/model/stores/headers.rs; database/src/{access,writer}.rs | Local next-tn10-archive-header-durable-context28/{header_archive,runtime_adapter}.blood; next-tn10-native-archive-header-storage/ | 26 cold +22 independent retained checks, 696 actual records by ID/ordinal, exact 16 shard images + manifest + pointer. No full current status/anticone persistence. |
| 30 C08 | consensus/src/processes/{ghostdag,reachability}/; reachability/{interval,tree,reindex}.rs | Local next-tn10-native-incremental-ghostdag/incremental_runtime_report.blood; next-tn10-incremental-archive-storage30/incremental_archive.blood | 23 logical +40 cold +1 independent cold; original64→128 incremental GHOSTDAG, moving root/FCS, 20,480 independent ancestry comparisons, exact restart snapshots. No current full graph. |
| 31 C09 | consensus/src/consensus/mod.rs; consensus/core/src/api/mod.rs; consensus/seq-commit/src/ | Local next-tn10-native-postimport-virtual31/postimport_virtual_command.blood; next-tn10-archive-postimport-storage31/virtual_archive.blood | 26 logical +49 cold +1 cold, original602→603,987→992, 1 removal/6 additions, exact sequence and seven ordered expected-state conditions, all74 old/new physical files. Private projection only. |
| 32 D08 | consensus/smt-store/src/processor.rs; consensus/src/consensus/mod.rs; crypto/smt/src/ | Local next-tn10-smt-snapshot-import-gate/{stream,archive}.blood; next-tn10-native-smt-import32/smt_import_command.blood; next-tn10-archive-smt-import32/smt_import_archive.blood | 27 logical +51 cold +1 cold, actual historical compact602 two lanes, six branch versions, grouped pending score index status, exact 3→6→8 files. No operational physical SMT/current stable marker. |
| 33 C10 | protocol/flows/src/ibd/trusted_data.rs; protocol/p2p/src/convert/model/trusted.rs; consensus/src/processes/pruning_proof/apply.rs | Local next-tn10-stored-trusted-metadata-auth/{metadata,current}.blood; next-tn10-native-stored-trusted-auth33/stored_trusted_command.blood | 67 integrated +33 independent, exact128 archived raw metadata,533 sparse entries before projection against actual two cold stores18+5 files; separate old isolated genesis proof 251 levels verifies only configured genesis. No complete trusted/current roster or new peer. |
| 34 P10 | protocol/flows/src/ibd/{proof,streams,flow}.rs; consensus/src/consensus/mod.rs; crypto/muhash/src/ | Local next-tn10-pruning-utxo-transport/{transport,archive}.blood; next-tn10-pruning-utxo-transport34/pruning_utxo_command.blood; next-tn10-receiver-utxo-import34/utxo_import_archive.blood | 42 logical +71 cold +1 cold; original602 exact receiver Data90,329B+Done3B,987 typed UTXOs, whole MuHash, private fresh import2→3→68, moved point and missing Done actual refusal. Prior captured local genesis empty stream separate; no current stable/import. |
| 35 C11 | consensus/src/processes/pruning_proof/{mod,apply}.rs; reachability/; ghostdag/ | Local next-tn10-native35-proof-base/; next-tn10-proof-apply-qualified/qualified.blood; next-tn10-native-proof-apply35/{proof_apply_command35,proof_apply_report35}.blood; next-tn10-proof-apply-archive35/{proof_apply_archive,proof_state_codec}.blood | 30 logical +71 cold +1 cold, original PP206 255 levels/471 occurrences,191 graph,175 applied records/720 sparse counts,36,864 ancestry checks and12 exact physical files. Separately replays strict already-captured configured genesis251 levels, no fresh network. **Pre-prune full metadata historical shape, not the linked/filtered current V11 wire shape used by main.** Main has stronger structural linked-metadata reference; test evidence remains useful but no claim that this is production wire application. |

No double credit for previous regressions, raw test counts, code volume, agent number, or real tKAS funding. No wallet/mining/operational points earned. This mapping is a reconstruction of the historical partial rubric, not a claim that all named features are individually complete.

## 4. Immutable local evidence index, not yet published as source

The corresponding candidate verification packages have source/receipt SHA256SUMS manifests; these are exact fingerprints of the checked local packages, not self-proving test outcomes or GitHub URLs. Prior dev branch was published only through 26. Subsequent package source is not present there. The separately progressing main must not be overwritten or conflated with Ivy's local estimate; independent architect review should verify files once supplied, and assign combined points only for non-overlapping gates. Every package can be reproduced from the pinned upstream and fixed source closure using its documented scripts. Source/path names here are repository-relative logical package paths, not private filesystem locations.

| Score | Candidate package | Manifest SHA-256 |
|---|---|---|
| 27 | next-tn10-native-archive-nonzero-reorg | ba9d5111bd18a39db46b348dfa28b11a8533a839e88765fbc60664a1b0f03cbc |
| 27 | next-tn10-archive-nonzero-reorg-storage | 2c097e9474e9664cb65ff93faa9c6a23631065077bb5f30c1e6918f9fe571b87 |
| 28 | next-tn10-native-archive-header-processing | beddf5fcac7d087863a3dafabf26656dae99054c9850dcf3b5d69be31a960299 |
| 28 | next-tn10-native-header-processing695 | 5bb54e4406d9b3abb698927c99262a13d53b8b7f831cb5d588840bbf4567e014 |
| 29 | next-tn10-native-archive-header-storage | 363161edb7264cae543620ad3b22e7b99d1d652cf7150bf44cc46f8b181a81ca |
| 29 | next-tn10-archive-header-durable-context28 | bf9eff53f1a03cb8e41ccea52d3d18ab44b1b3496b2c6df2d70770310cc4a4ea |
| 30 | next-tn10-native-incremental-ghostdag | acf76f8e12d475a891a0b51c849f96234cf1e6a9d8592f178503b7a70b9491e6 |
| 30 | next-tn10-incremental-archive-storage30 | 9c6b07705f5563ac7a554b5cdb7ea6d6df485c63535fa20d53f355975a640106 |
| 31 | next-tn10-native-postimport-virtual | 4d3e3792e2397de97d84f3ac0335baee06694a08100f8dcf39547a8713f6ae85 |
| 31 | next-tn10-archive-postimport-storage31 | 4c00d1fb45976d6daa1a57ba95fe7b294c152417e5fe7f71375c5764a4990948 |
| 32 | next-tn10-native-smt-import | 3ae5c31658a2730747fcc893c7af4cbf51f56ee79edd01bf1df0b8ac4e6bfbcc |
| 32 | next-tn10-archive-smt-import32 | 9602a3049d6f25450400272efe46544b493e88ce5c9d42242018996ae170bfa0 |
| 33 | next-tn10-native-stored-trusted-auth33 | 159e93aa36b2ec15b68196bf33065b139cc0c0e0bf1e3e2cf4ffeca2729bbffd |
| 33 | next-tn10-stored-trusted-auth33 | ac5c643ae02988c32283d464b9e3934cca868a47c280ddc166ca65fda1f4321c |
| 34 | next-tn10-native-pruning-utxo-import34 | 490f758707214c3c8b04faadba5f5219410faef57fc65c82c74fa513c2821252 |
| 34 | next-tn10-receiver-utxo-import34 | 22d331e5dbc5b7478b99276cc7622e0e1aa1cf5788d7674673138b89fc8c8167 |
| 35 | next-tn10-native-proof-apply35 | 8e2925e02efd05974682196d5c18066a619e43400f45fa16f4fa0604312a520c |
| 35 | next-tn10-proof-apply-archive35 | 11c13b018d66d55264e02a95e16541c678787f7e91c5c1d12a0d7af3fc56bb52 |

## 5. Remaining 65 weighted acceptance gates (proposed explicit audit checklist)

These are proposed one-point **remaining requirements**, grouped to reconcile the original 7 category weights; not a contemporaneous official 100-item roadmap or a claim the previous 35 are completed individual gates. All remain OPEN, some with partial source/tests already in main or Ivy work. Dot should validate, split or merge gates and prevent overlap before crediting. A gate is earned only with native integrated and source-appropriate parity, with live/production evidence for gates specifically requiring it.

| ID | Outstanding acceptance check | Exact upstream source region | Status |
|---|---|---|---|
| F06 | Complete all canonical header/block/transaction versions and all malformed encoding variants | consensus/core/src/{header.rs,block.rs,tx.rs,hashing/} | OPEN |
| F07 | Complete canonical consensus hashes, domains, streaming edge cases and independent cross-platform oracle | crypto/hashes/src/ | OPEN |
| F08 | Complete uint192/256/320 work, precision, overflow and target arithmetic parity | math/src/; consensus/pow/src/ | OPEN |
| F09 | Complete native PoW target/header validation across active network versions and adversarial cases | consensus/pow/src/; consensus/core/src/hashing/ | OPEN |
| F10 | Complete all address/script public key encodings and network-specific address rules | crypto/addresses/src/; consensus/core/src/ | OPEN |
| F11 | Complete secp256k1/Schnorr/ECDSA verification and canonical signature hash, audited dependency boundary | consensus/core/src/hashing/; crypto/txscript/src/ | OPEN |
| F12 | Complete native MuHash, merkle, sparse Merkle proof/commitment formats and malformed/edge cases | crypto/{muhash,merkle,smt}/ | OPEN |
| F13 | Complete per-network activation and parameter profiles for the pinned release | consensus/core/src/config/; consensus/core/src/network.rs | OPEN |
| F14 | Complete canonical public protobuf/Borsh/JSON conversion coverage for consensus/p2p models | protocol/p2p/src/convert/ | OPEN |
| F15 | Differential/fuzz conformance for fundamental primitives, no unsupported silently accepted cases | crypto/; math/; consensus/core/ | OPEN |
| C12 | Full ordinary header contextual validation with authentic predecessor status, difficulty and timestamps | consensus/src/processes/; consensus/src/consensus/ | OPEN |
| C13 | Complete GHOSTDAG coloring, merge-set order, reachability and reindex under actual current DAG | consensus/src/processes/{ghostdag,reachability}/ | OPEN |
| C14 | Full DAA and PMT authenticated sample/cache histories, not just supplied archive windows | consensus/src/processes/{window,difficulty,past_median_time}.rs | OPEN |
| C15 | Complete indirect-parent, level, merge-depth and finality rule validation | consensus/src/processes/; consensus/core/src/config/ | OPEN |
| C16 | Authentic non-genesis pruning proof, strict PoW and actual MLS superiority against local defender | consensus/src/processes/pruning_proof/mod.rs | OPEN |
| C17 | Actual V11 trusted-data linker/order, complete trusted roster, bodies and ancestry authentication | protocol/flows/src/ibd/trusted_data.rs; protocol/p2p/src/convert/model/trusted.rs | OPEN |
| C18 | Actual authenticated proof application with canonical status, true local point and depth context | consensus/src/processes/pruning_proof/apply.rs | OPEN |
| C19 | Full block-body and merkle, size, resource and all consensus admission checks across active rules | consensus/src/consensus/; consensus/core/src/block.rs | OPEN |
| C20 | Full transaction signature/script/resource/covenant/opcode validation including activated versions | crypto/txscript/src/; consensus/core/src/tx.rs | OPEN |
| C21 | Full UTXO multiset acceptance, maturity/sequence, mass/fees and coinbase/subsidy parity | consensus/core/src/{mass,utxo}/; consensus/src/processes/ | OPEN |
| C22 | Complete KIP-21 sequence/SMT state transition and protocol activation across real branches | consensus/seq-commit/; consensus/smt-store/ | OPEN |
| C23 | Real current selected-chain virtual-state recomputation and transaction/body status outcomes | consensus/src/consensus/; consensus/src/model/stores/ | OPEN |
| C24 | Actual current DAG reorganization with independent complete accepted-transaction/order/index parity | consensus/src/model/stores/{utxo_diffs,selected_chain}.rs | OPEN |
| C25 | End-to-end independent acceptance of genuine current blocks under all active rules vs reference | consensus/; testing/integration/ | OPEN |
| D09 | Actual authenticated current pruning snapshot import and one durable authoritative publication boundary | consensus/src/consensus/mod.rs; consensus/src/model/stores/ | OPEN |
| D10 | Operational SMT branch/lane/score index and retention pruning with authenticated current state | consensus/smt-store/; consensus/seq-commit/ | OPEN |
| D11 | Full non-genesis current UTXO/status/tip/index persisted stores and exact consistent cold reads | consensus/src/model/stores/ | OPEN |
| D12 | Current multi-store atomic commits, crash recovery and reorg across status, UTXO, indexes, pruning | database/; consensus/src/model/stores/ | OPEN |
| D13 | Verified pruning and garbage collection under complete archive/current-state authority and resource bounds | consensus/src/processes/pruning_proof/; database/ | OPEN |
| D14 | Corruption, concurrency, interruption, fsync/power-loss and recovery consistency on supported filesystems | database/; testing/integration/ | OPEN |
| D15 | Bounded full-node persistence, capacity, upgrade and migration/backward compatibility on real data | database/; consensus/; daemon/ | OPEN |
| P11 | Public-network authorized working peer lifecycle, actual address discovery/selection/reconnect and limits | components/{addressmanager,connectionmanager}/; protocol/p2p/ | OPEN |
| P12 | Actual non-genesis current proof/trusted data/headers with complete original IBD order and independently validated authority | protocol/flows/src/ibd/ | OPEN |
| P13 | Actual public Testnet10 end-to-end synchronization to independently verified valid tip from scratch | protocol/flows/; consensus/ | OPEN |
| P14 | Complete current block/transaction/orphan/mempool relay, request scheduling, conflicts and adversarial unsolicited messages | protocol/flows/src/v10/{blockrelay,txrelay}/; protocol/flows/src/flowcontext/ | OPEN |
| P15 | Sustained multi-peer sync/relay, reconnect and reorg interoperability; protocol version/resource/DoS coverage | protocol/; components/connectionmanager/; testing/integration/ | OPEN |
| R02 | Complete compatible gRPC RPC method and status/error schemas across real node state | rpc/grpc/; rpc/core/src/api/ | OPEN |
| R03 | Complete compatible Borsh/JSON wRPC server/client/subscriptions and reconnect behaviors | rpc/wrpc/; rpc/core/ | OPEN |
| R04 | Full getBlock/getHeaders/getDAGInfo and transaction context/verbose/proof responses | rpc/service/; rpc/core/src/model/ | OPEN |
| R05 | Complete real UTXO indexes, wallet lookup/cursors and reorg consistency | indexes/utxoindex/; indexes/processor/ | OPEN |
| R06 | Real block/virtual/sink/pruning/UTXO notifications and sequence/order, subscription/backpressure | consensus/notify/; notify/; rpc/core/src/api/notifications.rs | OPEN |
| R07 | Complete real mempool/RBF/fee estimate/transaction submission RPC behavior | mining/src/{mempool,feerate}/; rpc/service/ | OPEN |
| R08 | Proof-backed selected-chain and historical/archive lookup at complete real node scope | indexes/; rpc/service/; consensus/ | OPEN |
| R09 | Full compatibility of SDK/client/wasm-facing interfaces and integration example behavior | consensus/client/; rpc/wrpc/wasm/; wasm/ | OPEN |
| R10 | RPC authentication/binding, invalid/malformed request coverage, concurrency and resource policies | rpc/; testing/integration/ | OPEN |
| W01 | Independent wallet key derivation, seed/address formats and audited cryptographic security | wallet/keys/; wallet/bip32/; wallet/core/ | OPEN |
| W02 | Complete native wallet UTXO discovery, account state, reorg and persistence | wallet/core/; wallet/native/; indexes/ | OPEN |
| W03 | Independent wallet transaction selection, fee/change, script and unsigned construction parity | wallet/core/; consensus/core/src/ | OPEN |
| W04 | Audited Blood signing/verification and compatible transaction submission with authorized separation | wallet/; consensus/core/src/sign.rs | OPEN |
| W05 | Complete PSKT/import/export/multisig wallet workflows | wallet/pskt/; wallet/core/ | OPEN |
| W06 | Native wallet CLI and RPC/client integrations; real testnet operation only after owner approval | cli/; wallet/native/; wallet/wasm/ | OPEN |
| W07 | Independent mining templates/coinbase/mempool block assembly and reference comparison | mining/src/block_template/; consensus/ | OPEN |
| W08 | Full supported mining protocol/template RPC and isolated valid block production verification | protocol/mining/; mining/; rpc/ | OPEN |
| W09 | Compatible daemon/CLI config, commands, diagnostics and additional node services | daemon/; kaspad/; cli/ | OPEN |
| W10 | WASM, public libraries/SDK, bridge/client feature parity and documented alternatives | wasm/; wallet/wasm/; bridge/ | OPEN |
| O01 | Reproducible release build and dependency/compiler provenance for independent Blood node | kaspad/; daemon/; build-info/ | OPEN |
| O02 | Supported OS/architecture builds, installation and compatibility documentation | daemon/; system-info/; utils/ | OPEN |
| O03 | Independent audit of consensus and cryptographic implementation, unsafe/FI/ownership boundaries | consensus/; crypto/; wallet/ | OPEN |
| O04 | Fuzz coverage and differential large inputs, malformed protocol and failure conditions | crypto/muhash/fuzz/; math/fuzz/; testing/integration/ | OPEN |
| O05 | Network interoperability and long soak with real compatible independent peers and reorgs | protocol/; testing/integration/ | OPEN |
| O06 | Resource bounds/performance and actual storage/CPU/RAM benchmarks including pruning/sync | metrics/perf_monitor/; database/; consensus/ | OPEN |
| O07 | Operational reliability: logs, monitoring, metrics, rate limits, resource exhaustion | metrics/; system-info/; daemon/ | OPEN |
| O08 | Upgrade, migration, rollback and disaster recovery procedure/verification | database/; daemon/; testing/integration/ | OPEN |
| O09 | Independent full-repository source parity audit against the pinned crate/feature inventory and active rules | Cargo.toml; source inventory of 71 manifests | OPEN |
| O10 | Reviewed security, reproducible release, runbook and explicitly authorized supported production/Testnet readiness certification | all components; testing/integration/ | OPEN |

## 6. Reconciliation and decision

The closest shared main inspected during this audit had its own newer dynamic 108-body acquisition, joint state/cold recovery and structural source proof differentials. It is not a sum of independent assistant percentages. Compare exact source/PRs, use main as the shared architectural source of truth, integrate only distinct improvements. Main’s filtered linked trusted V11 metadata and the local full pre-prune proof fixture differ; the latter is not a substitute for protocol-specific current linked metadata. The outstanding critical path is authenticated current non-genesis pruning proof and genuine local predecessor/status/history, followed by original IBD order, complete proven SMT and UTXO import, authenticated bodies/context, actual current tip and restart. Security/operational gates remain open. No claimed first-in-world, current live sync or production readiness.

Review request: validate the source inventory and category weights; reconcile the 15 baseline uncertainty and 20 recorded increments; independently rerun published receipts, inspect later local packages when made available; then freeze a shared criterion-based 100-point scorecard. The figure 35 should be treated as an evidence-supported **estimate**, with its scope and limits, until that review is complete.

## Appendix: independently fetched immutable public source/receipt blobs

The table records the exact Git blob objects of representative early source/receipts and published later native milestones. Open each link at the stated commit; the independent actor fetched these paths and confirmed the blob IDs. This is a source-presence audit, not a rerun of each historical case during this new scorecard preparation.

| Snapshot | Public path | Git blob |
|---|---|---|
| early-16 | [blood-port/consensus-header/header.blood](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/0c2d25787e522d5cbc91ead7e1ac84a8f5b11b94/blood-port/consensus-header/header.blood) | 7b7c22aea5ead7f97a10228f04c6ed29e11e3072 |
| early-16 | [blood-port/consensus-header/VERIFICATION.md](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/0c2d25787e522d5cbc91ead7e1ac84a8f5b11b94/blood-port/consensus-header/VERIFICATION.md) | 9fefeaecaff6f8f9a8b4ee29655f3db318ad1ac9 |
| early-16 | [blood-port/consensus-hash/hash.blood](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/0c2d25787e522d5cbc91ead7e1ac84a8f5b11b94/blood-port/consensus-hash/hash.blood) | 581cd15ad113bf9d918fd2f6492c86dfb414cb5c |
| early-16 | [blood-port/transaction-codec/tx.blood](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/0c2d25787e522d5cbc91ead7e1ac84a8f5b11b94/blood-port/transaction-codec/tx.blood) | 8f3935ee64edf856f45e3d71f593f69acf4f2c41 |
| early-16 | [blood-port/transaction-codec/VERIFICATION.md](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/0c2d25787e522d5cbc91ead7e1ac84a8f5b11b94/blood-port/transaction-codec/VERIFICATION.md) | 7240a137400e2aeb742ad3c6237ef6ace41215d8 |
| early-16 | [blood-port/pow-validation/pow.blood](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/0c2d25787e522d5cbc91ead7e1ac84a8f5b11b94/blood-port/pow-validation/pow.blood) | 2fc1872470ecc7b5183883ad1156d66843a101f7 |
| early-16 | [blood-port/pow-validation/VERIFICATION.md](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/0c2d25787e522d5cbc91ead7e1ac84a8f5b11b94/blood-port/pow-validation/VERIFICATION.md) | f96055aa8661040bc413e3c3d77519d904ce5c9f |
| early-16 | [blood-port/ghostdag-coloring/coloring.blood](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/0c2d25787e522d5cbc91ead7e1ac84a8f5b11b94/blood-port/ghostdag-coloring/coloring.blood) | 59caacc4b0a07c9cc276e30681ca9330c22104c5 |
| early-16 | [blood-port/block-validation/isolation.blood](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/0c2d25787e522d5cbc91ead7e1ac84a8f5b11b94/blood-port/block-validation/isolation.blood) | e138313333bdb92954a88fc1e2ac237a12492855 |
| early-16 | [blood-port/utxo-state/state.blood](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/0c2d25787e522d5cbc91ead7e1ac84a8f5b11b94/blood-port/utxo-state/state.blood) | bf5bb468a45ea0476fa180eabc19e1706d2372b2 |
| early-16 | [blood-port/archive-sharded-state/VERIFICATION.md](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/0c2d25787e522d5cbc91ead7e1ac84a8f5b11b94/blood-port/archive-sharded-state/VERIFICATION.md) | 1597909780aef029b92feb5c250c1a4af04413a4 |
| early-16 | [blood-port/storage-state-lab/score_index.blood](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/0c2d25787e522d5cbc91ead7e1ac84a8f5b11b94/blood-port/storage-state-lab/score_index.blood) | 796979b53b1f425c36e4a6d6314d6a4cb00bd4e6 |
| early-16 | [blood-port/storage-state-lab/VERIFICATION.md](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/0c2d25787e522d5cbc91ead7e1ac84a8f5b11b94/blood-port/storage-state-lab/VERIFICATION.md) | d406ac3388f340756e8053767f71030f92a9e7a3 |
| early-16 | [blood-port/node-rpc-genesis-parity/app/parity.blood](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/0c2d25787e522d5cbc91ead7e1ac84a8f5b11b94/blood-port/node-rpc-genesis-parity/app/parity.blood) | a49145fe683a3e29b75e5c92557c66acedd36bb9 |
| early-16 | [blood-port/node-rpc-genesis-parity/VERIFICATION.json](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/0c2d25787e522d5cbc91ead7e1ac84a8f5b11b94/blood-port/node-rpc-genesis-parity/VERIFICATION.json) | e202d2dd41b0411ffdeba99e82c6c245e325901e |
| early-16 | [blood-port/peer-rust-reference-sync-loopback/VERIFICATION.json](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/0c2d25787e522d5cbc91ead7e1ac84a8f5b11b94/blood-port/peer-rust-reference-sync-loopback/VERIFICATION.json) | 3efcd5afaa4f84ecc34d1e7d0c6164ee11daaf7e |
| 16 | [blood-port/next-tn10-native-loopback-proof-client/loopback_progression.blood](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/818eb9649cc0dc71d8e9050e855743b766375039/blood-port/next-tn10-native-loopback-proof-client/loopback_progression.blood) | f27c5e0e6d1df4ff435f34667180710aa5135f83 |
| 16 | [blood-port/next-tn10-native-loopback-proof-client/verified-official-reference.json](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/818eb9649cc0dc71d8e9050e855743b766375039/blood-port/next-tn10-native-loopback-proof-client/verified-official-reference.json) | 6fab83d7f33c121475e1748db6f398b695dea20b |
| 17 | [blood-port/next-tn10-native-trusted-progression/trusted_progression.blood](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/818eb9649cc0dc71d8e9050e855743b766375039/blood-port/next-tn10-native-trusted-progression/trusted_progression.blood) | 17525fb49826c4e2fe4c55f6ab23ff0872f8bfe4 |
| 17 | [blood-port/next-tn10-trusted-native-regression/INTEGRATED-VERIFICATION.json](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/818eb9649cc0dc71d8e9050e855743b766375039/blood-port/next-tn10-trusted-native-regression/INTEGRATED-VERIFICATION.json) | a785597bc2ba775ef07dd4bca38829e3a9966a01 |
| 18 | [blood-port/next-tn10-native-header-progression/header_progression.blood](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/818eb9649cc0dc71d8e9050e855743b766375039/blood-port/next-tn10-native-header-progression/header_progression.blood) | d6799eafddf1c1cbac3977437dff18f01d7f486b |
| 18 | [blood-port/next-tn10-native-header-progression/archive_range_review.blood](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/818eb9649cc0dc71d8e9050e855743b766375039/blood-port/next-tn10-native-header-progression/archive_range_review.blood) | c111894d660234619b21c8622f6752a5b15d9f53 |
| 18 | [blood-port/next-tn10-ibd-header-regression/NATIVE-VERIFICATION.json](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/818eb9649cc0dc71d8e9050e855743b766375039/blood-port/next-tn10-ibd-header-regression/NATIVE-VERIFICATION.json) | 8071bb14445df519e3ac69e40abb893ce2bf9263 |
| 19 | [blood-port/next-tn10-native-body-progression/body_progression.blood](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/818eb9649cc0dc71d8e9050e855743b766375039/blood-port/next-tn10-native-body-progression/body_progression.blood) | 9d27accf52c3b6fd3f240c3271994d93813e76e9 |
| 19 | [blood-port/next-tn10-native-body-progression/archive_body_review.blood](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/818eb9649cc0dc71d8e9050e855743b766375039/blood-port/next-tn10-native-body-progression/archive_body_review.blood) | 048aa28311e87c89af0e582a7c29c6479ad79506 |
| 19 | [blood-port/next-tn10-ibd-body-regression/NATIVE-VERIFICATION.json](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/818eb9649cc0dc71d8e9050e855743b766375039/blood-port/next-tn10-ibd-body-regression/NATIVE-VERIFICATION.json) | c11a15a0a5fec4d50054548a2d4f349fa6cce959 |
| 20 | [blood-port/next-tn10-native-postbody-progression/postbody_progression.blood](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/818eb9649cc0dc71d8e9050e855743b766375039/blood-port/next-tn10-native-postbody-progression/postbody_progression.blood) | b65dbe05e788f3103c9445b9afe9b978e7264c30 |
| 20 | [blood-port/next-tn10-native-postbody-progression/independent-postbody-receipt.json](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/818eb9649cc0dc71d8e9050e855743b766375039/blood-port/next-tn10-native-postbody-progression/independent-postbody-receipt.json) | 6decbcc4a6b6b9a0e37fce6b287fdd6ee865f8b7 |
| 21 | [blood-port/next-tn10-native-relay-progression/relay_progression.blood](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/818eb9649cc0dc71d8e9050e855743b766375039/blood-port/next-tn10-native-relay-progression/relay_progression.blood) | 1f03b7bbd9be62ab5109b8e50d13ace758465120 |
| 21 | [blood-port/next-tn10-native-relay-progression/independent-relay-receipt.json](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/818eb9649cc0dc71d8e9050e855743b766375039/blood-port/next-tn10-native-relay-progression/independent-relay-receipt.json) | f2ad3d33ae41e7f47c913c53f1f2566f4f297fc2 |
| 22 | [blood-port/next-tn10-native-relay-dependency-integration/dependency_review.blood](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/818eb9649cc0dc71d8e9050e855743b766375039/blood-port/next-tn10-native-relay-dependency-integration/dependency_review.blood) | de91a5c5fe803074d5c7345a2ec6e994fbe36999 |
| 22 | [blood-port/next-tn10-native-relay-dependency-integration/independent-dependency-receipt.json](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/818eb9649cc0dc71d8e9050e855743b766375039/blood-port/next-tn10-native-relay-dependency-integration/independent-dependency-receipt.json) | 66a3c1b68cb88fc84a2a29d05e9b376df893d828 |
