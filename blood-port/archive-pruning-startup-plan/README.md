# Original archive pruning checkpoint startup plan

Blood-native v0.10, exact original Custom450 Devnet **skip-PoW** archival
proof/state. A deterministic authenticated archival checkpoint interface for
node startup tests, not a live consensus database import. Actual original
point206 fails ordinary fixed PoW under the existing non-skip pruning header
validator. The code explicitly records that refusal, and cannot issue a live
network startup token. No external request, signing/mining, new transactions,
keys or funds.

## Pinned source and actual dependencies

Rusty Kaspa v2.3.0 commit `2607c4629fe3eddad4e957247c6955358fc96e04`.
Original public `testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz`
SHA256 `b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970`.

- `archive-pruning-finality-authority` and `archive-pruning-body-authority`:
  genuine original 1200 retained canonical header history with exact
  GHOSTDAG/pruning sample/point and pointed history, actual known 321 original
  body/ordinary accepted-state prefix, and genuine non-genesis point206
  snapshot of 198 typed accepted-past UTXOs with exact original MuHash and
  68-row first-parent seqcommit threshold segment. Header-only points402/602
  cannot issue a snapshot.
- `archive-context-windows`: exact immutable original canonical 320
  header/body context: full retained graph, DAA/PMT sampling, original
  declared roots, measured immutable original proof levels/failure. Bind
  independently against all 320 original IDs and selected/blue/DAA/work
  records in larger pruning authority.
- `full-window-history-authority`: opaque exact complete-capacity DAA and
  PMT proof at original archived **local tip320**. The actual point206
  historical PMT window has 20 samples, below full capacity27. It has
  complete genesis-rooted *available* context only. Never mislabel the
  tip320 full-capacity proof as a proof of point206 window capacity. Exact
  expected tip receipt source pin
  `0cd442f4e70d686e7e67a2fd7605dd2ed9d3029a7fa1209d6b9e06dfc8cde3af`,
  proof pin `8fe098630e911124a3898c4a43dd98c659fc3843f5ebce78027140974f902203`.
- `pruning-proof-authentication` canonical header/PoW gate called on the actual
  original point206 preimage: canonical hash/root/identity matches, but
  ordinary non-skip `check_canonical_headers` returns **InvalidPow(0)**.
  This is an actual invoked existing proof-validation gate, not claimed
  complete MLS proof superiority. A valid no-skip current proof, current
  pruning authority, trusted header/body and SMT state, live virtual state
  and actual import are separate missing prerequisites.
- Rust `database/src/registry.rs::PruningUtxoset=11`,
  `consensus/src/model/stores/pruning_meta.rs` and `utxo_set.rs`:
  actual physical pruning UTXO key prefix11, compressed outpoint fragment,
  current canonical bincode UtxoEntry serialization via existing Blood
  `storage-codec`/`storage-value`. No active `PruningPoint`, `PruningUtxosetPosition`,
  stable flags, retention, SMT or virtual prefix27 state fabricated. We carry
  logical historical point/segment references and exact known UTXO rows in an
  archival checkpoint only. No actual Rust RocksDB layout or state writes.
- Rust `consensus/src/processes/pruning_proof/apply.rs`,
  `consensus/src/processes/pruning.rs` and virtual processor: a valid actual
  import would require MLS + genuine current context, consistent selected
  chain/pruning/seqcommit segment, trusted anticone/SMT and UTXO commitment,
  then actual state application. This module verifies the narrower meaningful
  archived counterpart and blocks that current path.

## Canonical API

Namespace `kaspa.archive_pruning_startup`:

1. `prepare(snapshot,headers,archive,tip,point_raw)` consumes only genuine
   opaque original `Snapshot`, `Authority`, `Archive` and `FullWindowProof`
   of exact point206 and local tip320, with canonical original point header
   preimage. Strict scope (point206, syncer sink1199, source1200, 198 rows,
   68 segment, skip-PoW). Verify exact independent larger header authority's
   pointed history `[0,206]`, source point hash and declared original roots,
   all 320 canonical archive context IDs, selected parents, blue work/score
   and DAA counts. Exact full local proof scope/source/pin/subject/capacity,
   verify the actual complete window claim against its independently expected
   fixture pin. Validate point's real available DAA/PMT windows, expected bits
   and original header roots against the actual source. Run actual existing
   canonical pruning proof validation of original fixed header; require the
   observed non-skip InvalidPow result. Rebuild complete typed snapshot
   MuHash and compare entire state to actual opaque committed state.
2. Convert actual verified 198 UTXOs to exact physical prefix11 keys/current
   Bincode values. Re-decode each through both codecs and validate every field
   against original typed record; sort lexicographically by exact key;
   duplicates reject. This is the intended **pruning** UTXO map, not an active
   virtual state map. `physical_rows` returns readonly cloned key/value plan;
   `lookup` and `committed` preserve readonly typed original state. No caller
   UTXO row list, no active pointer, no disk writer.
3. Serialize canonical local `KBPRST01` v1 checkpoint: exact source pin,
   snapshot digest, actual point and syncer/local sink, point ID/UTXO root/
   sequence/genesis, exact original header preimage, point context digest,
   numeric bits/DAA/PMT/level and measured original failed proof bytes, actual
   complete local window proof and identity pins, exact point DAA/PMT sample
   rows + canonical IDs, actual pointed history and threshold segment + IDs,
   sorted length-delimited prefix11 key/value pairs, and explicit archive
   skip, fixed-proof refusal and no-live flags. Whole-body SHA256 trailer.
   Frame max1MiB, actual 28,125 bytes. This wire is own checkpoint format,
   not Kaspa protobuf or RocksDB.
4. `frame_pin(raw)` only checks local framing/hash, **not authority**.
   `restore(raw,independent_expected_pin,snapshot,headers,archive,tip,point_raw)`
   requires independently verified immutable source and all opaque prior
   evidence re-supplied on startup. Verify raw frame checksum and externally
   expected pin, freshly rederive complete plan from true source, compare
   whole raw bytes and actual newly derived pin. Wrong pin, malformed bytes,
   changed data with old checksum, and changed data with fresh rehashed
   checksum and freshly supplied mutated pin all reject. Recovered local
   `Plan` is source-rebound, not reconstructed from caller assertions in
   untrusted disk bytes. Root state is rechecked. `wire`/`pin` provide exact
   bytes; `report` advertises point/root/sequence and authority scope but
   always fixed proof rejected and live import disallowed. Real persistent
   startup consumer can use these bytes as offline evidence, not import.
5. `request_network_startup(plan)` always fails `NetworkProofRequired`;
   `NetworkStartup` private struct has no issuer. Separate compiler suite
   denies literal fabrication of `Plan`, external `NetworkStartup` and
   same-namespace cross-package impersonation. A positive archive restart
   does not grant current proof/state authority or physical database write.

## Independent precise fixture

Generator reads original source block archive, prior independent
point206 typed UTXO roster derivation, archive context receipt and exact
full-window receipt. Reconstructs point header preimage independently,
canonical sample row ID/position lists, actual prefix11 compressed numeric
outpoint key and canonical current bincode value bytes independently of Blood,
sorts exact map and computes full local checkpoint hash. Tests compare body
receipt, exact physical map digest and full checkpoint wire hash; independent
first raw key/value and exact logical UTXO preimage compared after lookup,
no Blood result used as expected oracle. Original complete MuHash remains
`1daf1e647c567efc8946989647ec121efa636710ab7bb94feba62efe844f35a1`.

- 198 typed physical pruning rows; digest `0cbbeb78182fe98616a9f24c1022ccdf88db4dceab9c98e1f7b816d65e9b82af`.
- 28,125-byte canonical restart checkpoint, pin `85db23497918f7a744a3f39f1f8dcf5d27000126959e99a9da9caaa974d80acf`.
- Full wire SHA256 `af72d2e44d77e8fdf6c047d73b08bff526d4fb7d29d0d2221f263a7b5ead99b4`.
- Actual point206 DAA203, exact sampled target bits505056199, PMT1231006606918,
  32 retained difficulty and 20 retained PMT samples. Existing full-window
  proof issued for tip320 and refused for 206 due genuine insufficient
  capacity; current no-skip pruning proof block admission refuses.
- Candidate point206 uses actual historic hash
  `7e8da42b8fc06848695a2146822144978af24edc3cbdc18554e58d9c60afd860`,
  snapshot digest `eca5602af0befccc9349998ade4edf9cd40c281ecede6bea53547a3fed8327ea`.

Source-only test harness reuses previous materialized original fixture,
compares byte-identical standalone copied namespace source and normalizes
only temporary manifests. No new large duplicate test fixture; actual prior
header fixture restored deterministically from verified ASCII chunk.

Reproduce with Blood0.0.22, verified Clang/LLD19.1.7, offline and
filesystem-backed TMPDIR:

```sh
python generate.py --check
ENGINE=vm bash run_tests.sh
ENGINE=native bash run_tests.sh
ENGINE=privacy bash run_tests.sh
```

Final evidence: VM1/1 and native2/2 test declarations passed, zero lint,
independent generator `--check`, 3/3 intended cross-package compiler refusals.
Native actual source-bound checkpoint included successful exact recreation and
restart plus wrong pin, corrupt and freshly resealed mutated wire rejections.
