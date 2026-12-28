# Optional original archival UTXO V2 wire source layer

This is an additive, source-only restricted archive query layer over the consolidated FullIndex scan and opaque immutable epoch. It is not an enabled RPC listener or current index.

Only the production overlay and native test integration files are bundled. Public archive golden request/reply pairs and the pure/native expected-vector Blood sources are regenerated in memory from the exact already-published Custom450 fixture manifest. No raw archive dumps, individual user wallet records, keys, private source paths, or duplicated golden-vector payloads are bundled. PROVENANCE.json retains exact original source58 and independent review manifest digests as references; the new public layer has its own external exact manifest.

Verify with verify_rpc_v2.py, explicitly supplying --rpc-v2-layer, --source48-ledgers, --node-source, --rust-source, --expected-layer-manifest (must be the published exact layer hash). PUBLIC-PINS.json lists the 15 canonical repository-relative source bindings. The source-only verifier hashes exact public source bytes and original reference bytes, derives three exact generated vector/test files without writing them, and compares both source48→source58 stage ledger compositions. Builder may call apply_rpc_v2(base,mode,layer,fixture,expected_manifest), passing the existing exact source48 in-memory map and exact canonical public fixture bytes. It returns a new mapping, not a compiler stage or runtime.

VM 139→142 files: three additions. Native 145→150: five additions and two exact test call-site insertions. Exact source58 final ledgers unchanged. No package/workspace/cap, transport, current dispatch, physical data, wallet planner or prior stage bytes changed.

The strict local original protobuf V2 shape permits only canonical Devnet addresses, explicit bounded limit and full owner-issued cursor echoed to the matching immutable snapshot; no arbitrary/default1000 upstream pagination parity or new current route. Every refusal terminal, exhausted scan closes, complete response cap65536 bytes. It remains a bounded captured-content query, not current-path/physical lease, globally exclusive token, planner or settlement authority. Preserve existing ordinary current NoUtxoIndex refusals and all existing archive/query/planner checks.

All new Blood compiler, VM/native and stock protoc verification UNRUN. See ACCEPTANCE.md. No alternate native route after existing failed isolation qualification; separately approved exact functional test environment only.
