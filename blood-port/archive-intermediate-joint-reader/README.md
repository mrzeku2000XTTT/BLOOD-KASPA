# Fresh offline native reader of the actual archival joint store

Separate read-only local CLI for the original Custom450 Devnet **skip-PoW archival** state. It reopens the actual prior `archive-live-intermediate-joint-reorg` native receiver's proof8 and joint/state/map178 files. No peer receive, public peer, current blockchain state, original historical captured network traffic, signing, funds, mining, or spendability. No previous package edits. The executable declares Fs/Env/Stdio, not Net; the test uses a fresh private PID/network namespace with only loopback and no external routes. The broader existing dependencies retain their prior other legitimate source APIs; this CLI calls no writer or listener.

## Proof-bound read path

- `pack_actual.py` packs exact prior observed native459 application envelopes into the existing pinned `KBAWHSM1` format. The verified new joint receiver received exactly those actual raw bytes. During this test it additionally reads the actual fresh-resume native receiver event log and independently checks every recorded direction and byte against the pinned earlier actual capture. No re-created expected response content, no new peer accept or send. Blob342069 bytes SHA `41e4c462ced116738b1bf05a6779923738872dbf2d69796900874317c4c51684`.
- `offline_gate.blood` replays those existing bytes in memory through prior **pure** `kaspa.archive_smt_complete` native verifier. Each outgoing request is compared to the actual recorded outgoing bytes, each incoming frame consumed in previous exact order, including actual KIP21 SMT proof and shortcut. Source/plan/headers/metadata must match independently pinned original reference context. Exact projection removes only actual three SMT events to get previous exact456 capture; read-only reopen of actual durable proof pointer/immutable manifest and all three staged proof objects; native existing `bind_whole` revalidates the actual original canonical body/UTXO history and retained context. Existing original depth and virtual join gates also rerun to exact pinned identities. No call to `apply_live_smt`, install, commit or writer; no full5000 replay and no fake FullProof.
- The actual sealed original `Complete` contains prior body Proof and IbdRange; `joint_milestones` rederives the five exact original archival checkpoints. `open_joint_offline_reader` verifies the actual native joint active pointer and **entire committed immutable prefix** through requested active generation, all104 selected map pages and associated16 UTXO shards each. Existing `milestone_disk` recomputes MuHash of exact physical UTXO rows; map images, selected-chain forward/reverse and original reorg removals are cross-checked against real proof-derived chain/witness, not caller list. Only then sealed `JointOfflineReader` returned.
- All reads pin active joint generation as well as requested historical/active joint and corresponding state generation. Active mode must name actual active generation; explicit historical mode names an already committed exact prior generation under same expected active pointer. Zero/stale/wrong pins fail closed. Every query rechecks active pointer and exact immutable requested joint and bound UTXO manifest. Requested map pages are physically re-read with exact immutable checksums and redo decode against verified image; direct lookup verifies both directions, page range at most two contiguous forward pages. On final batch, checksum and identity of actual proof active pointer and immutable proof manifest rechecked. No partial JSON output on any failure.
- Complete native sealed proof and physical image verification at open covers all five original checkpoints (198,292,295,421,422 original UTXOs); `physical_oracle.py` separately decodes actual **physical bytes** with independent CRC/WAL/image parsing, recomputes all five MuHash roots, every original canonical UTXO sorted digest and both selected-chain maps; exact proof-derived original IDs and path pins. Actual selected chain counts68,84,84,109,109, so each actual path fits in one physical numeric forward page. Pagination verifies all entries in multiple *logical* bounded output pages; physical crossing127→128 is not present in this particular original fixture (earlier full-map reader separately tested it). Height means numeric selected-chain index, not DAA score or source row.

Read-only snapshot, not cross-store concurrent locking or guarantee that all unrequested post-open UTXO objects stay unchanged. Initial full physical verification and every requested map page/metadata pin rechecked. Result includes exact archival state root and source/receipt pins, no current or spendable state assertion.

## Query tape `KBJQR001`

Little endian: 8-byte magic, four nonzero exact 32-byte pins (proof generation, active joint generation, requested joint generation, requested UTXO state generation), u8 mode 0 active archive or 1 historical archive, u8 revision0..4, u16 query count1..32, then query records:

- tag1 status;
- tag2 u64 selected-chain numeric height/index (absent above highest returns null);
- tag3 exact32-byte block ID (absent returns null);
- tag4 u64 offset + u16 limit1..128. Offset0..total inclusive, terminal empty page, nextOffset null exactly terminal.

Max2048 bytes tape, max32 operations, total page limits≤1024. CLI JSON Lines per result, buffered until whole batch and final generation recheck succeed. Includes archive-only and no-current flags, exact proof/active/requested joint/state pins, state root/sequence/count, requested mode. Use `make_query.py` to pack the client tape. Example final archive row320:

```
python make_query.py --proof 0ed618585c7ea575034347c8fb74154d94bfd8d4958fe08e60f091da399aec1d \
 --active 52e39dcf57de6d5335cd7b2971ef868eded6d165018004f37a00ff03472e07b6 \
 --joint 52e39dcf57de6d5335cd7b2971ef868eded6d165018004f37a00ff03472e07b6 \
 --state 5b7ffcf256249f79a536092aa4e8cc6e621263de0a0d23749bfdec9db156710f \
 --mode active --rev 4 --status --height 108 --page 0:32 --out query.bin
archive-intermediate-joint-reader query PROOF_PREFIX STATE_PREFIX ARCHIVE PLAN HEADERS METADATA LOCAL ACTUAL459 QUERY_TAPE --archive-skip-pow-only
```

The source and prior actual native root evidence remain archival. Current-node or production-RPC use is out of scope.

## Reproduce

Verify Blood0.0.22 and native Clang/LLVM19, Linux unshare, private disk-backed workspace. `PROOF_PREFIX` and `STATE_PREFIX` must be actual prior native joint receiver stores, `INPUTS` the original pinned independent source files; optionally set `ACTUAL_LOG` to actual native prior fresh-resume client log. If omitted, pack the frozen prior actual raw capture verified identical by actual joint receiver. Source material remains original official public fixture. The runner verifies/unpacks original physical bytes independently, then fresh actual native offline queries on copies; no producer, peer or writer invoked.

```
BLOOD=/path/to/blood WORKDIR=/private/work PROOF_PREFIX=/private/live/proof \
 STATE_PREFIX=/private/live/state INPUTS=/private/original/source ./test.sh
```
