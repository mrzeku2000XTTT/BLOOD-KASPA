# Actual archival point206 checkpoint lifecycle (existing journal)

Original public Custom450 Devnet **skip-PoW**, archival-only Blood-native
checkpoint/restart. Actual original pruning point206 has 198 independently
verified typed accepted-past UTXOs and exact original MuHash. Existing
`archive-pruning-startup-plan` canonical 28,125-byte wire explicitly records
that original unchanged header **fails the existing non-skip pruning
proof-of-work gate**. This package persists that immutable archival evidence
through the existing bounded journal, not a second journal or live virtual/
pruning database. No actual network proof acceptance, active pruning point,
UTXO-set position/stable flag, SMT or current network status. No network
calls, signing/mining, keys, wallet or funds.

## Existing exact lifecycle and boundary

- Pinned Rusty Kaspa v2.3.0 commit
  `2607c4629fe3eddad4e957247c6955358fc96e04`, original public
  `testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz`
  SHA256 `b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970`.
- Original pruning body/state and startup authority provide actual canonical
  point206, source1200, body prefix321, complete historical point sample
  context and independent full local tip320 window proof, exact history
  `[0,206]`, 68-row threshold segment and root. Actual `Plan` private fields,
  independently verified restore required.
- Actual prior `pruning-utxo-import`: existing nested BlockHeader and
  PruningPointUtxoSetChunk protobuf parser/encoder, incremental and full
  MuHash verification, canonical local `KBPPRN01` artifact. In-memory
  verification of original 198 UTXOs is legitimate; use `Pin` with
  **externally_authenticated=false**, because no valid non-skip network
  pruning proof. Existing `publish` intentionally refuses. Do not bypass
  this gate: no durable `KBPPRN01` authenticated-import artifact created.
  Instead an explicitly archive-only local checkpoint evidence view mirrors
  the independently source-rebound startup plan.
- Actual existing `utxo-persistence`/`storage-journal` canonical
  `KBP10DB!`/`KBPWAL01` snapshot/WAL create-pair, recover and rotate. Generic
  codec intentionally accepts prefix27 virtual UTXO shape and selected
  metadata keys but not real prefix11 PruningUtxoset. To avoid silently
  widening this virtual-state codec, existing source remains unchanged.
  This *isolated archival mirror* translates every actual physical prefix11
  key to mirror prefix27, exact value unchanged, verifies the complete
  importer mirror and original→mirror bijection, and preserves the complete
  original physical prefix11 plan bytes in a distinct archive marker. It is
  **not** real virtual state or actual prefix11 Rust RocksDB state.
- Persist archive-only marker `KBPARC01` at existing opaque metadata slot
  `[28,1]`: exact startup pin, regenerated in-memory importer artifact
  digest, startup wire length and exact original startup wire. This is not
  the Rust virtual-state serializer, has no live selected-chain forward/
  reverse metadata, no active/retention/pruning status, and cannot meet the
  existing validated live consensus state-witness contract. It is a typed
  isolated test-artifact marker using an existing storage slot, not a new
  generic codec or journal. No generic codec changes.

## Public interface

Namespace `kaspa.archive_pruning_lifecycle`.

1. `prepare(plan,expected_pin,header_wire)` requires genuine prior private
   point206 startup `Plan`, actual source wire checksum and independent
   expected pin, original scope and no-live flags. Recover all 198 typed
   records by decoding each actual physical prefix11 compressed key/current
   value and cross-checking against the plan's exact logical state lookup.
   Re-encode each key canonical, verify every field. Call existing pruning
   importer with exact reconstructed original header wire, root, ID and
   `externally_authenticated=false`. Append two original local fixture
   chunks of 99 rows each (canonical protobuf, not network traffic), explicit
   local chunk ordinals and Done. Actual incremental MuHash and canonical
   full rebuild compare to original root. Re-open canonical in-memory
   importer artifact with false auth, require exact bytes and root. Create
   mirror prefix27 key map with exact values matching prior importer
   snapshot and complete row count, no extra/omitted keys. Bind archive
   marker with actual independent startup pin and actual artifact hash. Use
   existing `kaspa.persist.initial` canonical image (revision0, 199 records:
   198 mirror rows + 1 exact archive marker). `Prepared` private.
2. `initialize(Paths{checkpoint,wal},prepared)` uses exact existing
   `kaspa.journal.create_pair`. Requires distinct nonempty paths, either both
   absent or both valid exact already existing. Each write uses existing
   stable atomic file protocol under private directory / serialized single
   writer. Two-file pair creation itself is not atomic; if only one exists,
   fail closed. No auto-repair or overwrite. Read back via `reopen` and
   require exact independently rebuilt image. Exact initialization idempotent.
3. `reopen(paths,fresh_prepared)` calls existing `kaspa.journal.recover`,
   requires revision0, no frames, no incomplete tail, exact full encoded
   checkpoint/wire/marker equality. Reject other valid-looking journal
   revisions or foreign/corrupt/missing state. No mutation or cleanup.
4. `restore_from_source(paths,expected_pin,snapshot,headers,archive,tip,
   point_raw,header_wire)` is true cold-start interface for the archive test
   scope. Recover prior journal and retrieve raw marker only as untrusted
   wire hint. Validate marker magic/length/expected pin/embedded frame
   checksum; call actual prior `archive_pruning_startup.restore`, which
   rederives full canonical startup plan from independently verified source
   snapshot, 1200 retained header authority, exact numeric archive context,
   full local window authority and original canonical header. Re-run local
   importer verification and exact mirror construction from the newly
   verified plan; compare whole persisted image. No checkpoint bytes or
   caller booleans can mint live authority. `Archived` is private;
   `source_plan`, `lookup`, `report` expose only the checked archived view.
5. `rotate` first requires exact previous archive checkpoint, then actual
   existing journal `checkpoint` rotation and exact readback; no automatic
   tail discard. `request_live_startup` always rejects. Report flags
   `archival_only=true`, `network_proof_authenticated=false`,
   `active_virtual_state=false`, `current_admission_allowed=false`.
6. Native tests exercise actual existing create/readback/idempotent create,
   cold source restore and exact rotate, separate missing-pair rejection,
   wrong independent pin, altered valid local journal revision via actual
   `append_commit`, corrupted checkpoint preserved, and actual `publish`
   on false-auth importer refuses without creating a file. Compiler negative
   tests reject external `Prepared` and `Archived` literal and
   same-namespace cross-package `LiveStartup` impersonation.

## Independent actual checkpoint bytes

Generator reconstructs the original point206 header protobuf with libprotoc
from exact compressed parent groups and original canonical source rows, exact
canonical full UTXO chunk from independent typed original selected coinbase
witness, exact existing `KBPPRN01` in-memory artifact, sorted mirror map with
current bincode values, own archive marker containing exact independently
encoded original startup wire, and exact existing revision0 image and WAL CRC
framing using Python `struct`/zlib; no Blood-generated expected result.

- Original actual startup pin `85db23497918f7a744a3f39f1f8dcf5d27000126959e99a9da9caaa974d80acf`.
- Exact original MuHash root `1daf1e647c567efc8946989647ec121efa636710ab7bb94feba62efe844f35a1`.
- Canonical local importer artifact digest
  `f778a84f9f4d4515d24a4408b15148c47ed5b76f339c12a25d70122417b7d5ab`;
  evaluated but not durably published as authenticated proof/import.
- Exact existing **48,434-byte** local checkpoint image
  SHA256 `99ad6afc9c8e7584937a545e49a12a1365bace10ad855e17348043e0339a09f5`.
- Existing **24-byte** canonical revision0 WAL anchor SHA256
  `98e03532ee2bbb0f4e7cb32c1bce4d6fcfa2708859a79bcb71b5eef54928b1e6`.
- No actual network traffic; canonical protobuf header/chunk reconstructed
  from original public fixture. No actual Rust binary differential or real
  RocksDB state import. No crash simulation claimed beyond existing journal
  contract and actual tested partial/altered/corrupt local file handling.

Reproduce using Blood0.0.22 and verified Clang/LLD19.1.7, offline, dedicated
filesystem-backed TMPDIR. Canonical header fixture requires pinned schema
and available local protoc. Native runner materializes prior original
large source fixture through its checked deterministic ASCII mechanism;
no duplicate large generated raw fixture in this package.

```sh
python generate.py --check
ENGINE=vm bash run_tests.sh
ENGINE=native bash run_tests.sh
ENGINE=privacy bash run_tests.sh
```

Final verification: VM1/1 and native2/2 declared tests passed, check and lint0;
3/3 independent compiler forgery denials; generator `--check` passed. Native
actual filesystem test performed exact source-rebound cold restart and
rotation, valid-altered-journal/missing-pair/corrupt-checkpoint rejection, and
proof-gated importer durable publish refusal; see `verification.log`.
