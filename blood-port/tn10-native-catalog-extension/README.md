# Native node coherent catalog status + extended observed-source acquisition

A source-only integration overlay linking the exact existing kaspa.tn10_native_node.Snapshot, native startup lifecycle, and kaspa.tn10_node_catalog_query.View. The existing native-node entry and network service sources are untouched so their independently pinned integration remains reproducible. The new command is a genuine native read-only CLI built from those exact same modules, with no separate current sync store or new journal. It can be merged into the original CLI dispatch after that combined source-pin update and rerun.

## Operator entry
Build with the pinned Blood 0.0.22/native clang19 staged workspace. The only production command in this overlay is:
  blood-native-catalog-status --offline-catalog-status NODE_PREFIX

This is explicitly the observed-source fixture catalog domain, not generic live network status. It requires the actual existing configured genesis checkpoint/lifecycle and the coherent catalog at NODE_PREFIX-catalog, sharing the node's own exact sync and candidate prefixes. Independently reconstructed source pools, archive Witness and full-source candidate Roster are required; marker row/count are only untrusted selector hints, not authority. It compares the original unified native snapshot and catalog adapter at the exact same recovered state, checks matching actual target row and write barriers, then prints JSON status. No writes, network or automatic restart. Production entry does not expose any fixture writer. The private test-only fixture-driver executable is compiled separately.

Library namespace kaspa.tn10_native_catalog_extension exports bind/startup+global, open (private-file read-only), status, candidate, archive_output. Existing startup and catalog-query exact authority and archive/current separation remains in force. The snapshot is opaque. To wire into a future single native CLI, stage extension.blood with its catalog-query dependency and retain existing startup/query library, then add the new status-only dispatch path or use the separate overlay binary. Do not bypass the current source/genesis and coherent global generation binding.

## Real original observed-source extension
All 251 full-source header proofs and first ten full body evidence in the indexed page roster are existing genuine original captured data. The current acquisition now has a separate independent extended replay oracle for the original first nine observed headers/bodies reachable from original row8. No external unknown ancestor was invented. The original ten canonical same-block body projections are independently checked against BlockHash, all full TransactionHash values and Merkle roots. The new known row4,5,3,1,2,0 response envelopes are **reconstructed offline using the official pinned protobuf encoder**, with exact original canonical headers/body data and assigned dry-run route IDs; they are NOT literal captured network traffic. The two original official v2.3.0 schema files are included verbatim under proto/ and independently matched to prior source pins (same upstream license as repo). No new nonce, signature, transaction or live peer activity.

The independently calculated source pools/route progression:
- Existing source 8 -> 7,8 -> 6,7,8 (original generations0..6).
- Original row4 on route403, row5 on route404, then expand [4..8] on next route405.
- Original row3 on405, row1 on406, row2 on407, then expand [1..8] on408.
- Route411 delivers original row0; other pending parent IDs are outside the supplied public body pool and remain unresolved. New committed source [0..8] renews four unresolved external direct-parent routes413..416. No prior route IDs authorize live transmissions.
- Exact 16 independent tape, phase-evidence, candidate and sync digests and global-catalog selection/index digests. The independent reconstruction stops at two conditional numeric suffix links, with no actual history authentication/complete DAA/PMT window. Current source counts/evidence are not current consensus acceptance. Current bridge's actual multi-route phase policy belongs to separate acquisition code; fixture writer uses underlying existing source-bound coordinator/acquisition and durable sync APIs.

Generation15: nine actual source headers and nine original isolated bodies, expected 103 input references, 37 cumulative source-pinned candidate evidence, 298 combined indexed evidence. These do **not** prove current accepted UTXOs. The historical archive remains original Custom450 row4996→5000 (6,816→6,820 UTXOs), explicitly not eligible for current TN10.

## Reproduction
- python3 generate.py --check --emit INPUT_DIR independently reconstructs source rosters and route inputs for the existing generic dynamic acquisition CLI. The manifest records exact source/protobuf pins, every generation, route, and independent marker digest.
- test.sh stages only existing used package source files; the query's unused giant duplicated test fixture is filtered, preserving the exact original helpers used by production query recovery.
- ./test.sh vm; ./test.sh native; ./test.sh cli; ./test.sh privacy. Dedicated scratch TMPDIR required. cli builds the read-only production binary and a separate private fixture writer; the Python supervisor only terminates its owned subprocess. No production node data or user wallets are accessed, no public network, current acceptance, signing, transfer, or live route transmission.
