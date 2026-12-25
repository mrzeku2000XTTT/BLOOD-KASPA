# Original historical archive: all three retained pruning-point advances through row 1052

Blood 0.0.22, Rusty Kaspa v2.3.0 pin `2607c4629fe3eddad4e957247c6955358fc96e04`. Original source `testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz`, exact Custom450 Devnet skip-PoW corpus. No current network admission, proof import, mining, active pruning point, physical deletion, signing, funds or persistent state changes.

## One shared native engine, preserved earlier fingerprints

This package does **not** commit another copy of the large native replay implementation. `engine.py` independently requires SHA-256 exact prior `archive-continuous-pruning-advance/{package,continuous,context,indexed,transactions,coloring,windows}.blood`, then stages the shared verified implementation under a distinct namespace, with only the explicit 1,053-vertex/1,052-source resource bounds and extra full-state root rebinds at 855/1052. Source input and transformed output digests are in the independent receipt. No prior source files are edited. Because the earlier opaque proof intentionally does not expose its internal sequence branches, the new bounded replay runs from the same genuine selected-parent state seed316 instead of pretending to resume private intermediate state or invoking both large replays. Prefix through657 is checked bit-for-bit against the already verified independent frame/context digests. `engine.py <empty existing directory>` stages re-usable exact Blood files; `run_tests.sh` does this into its isolated source-only workspace. Existing mismatched file is refused.

## Actual computation

Full 1,053 original canonical header/body contexts (genesis +1052 source rows). Original exact pinned 1200-header authority supplies independently derived historical pruning claims. Same GHOSTDAG, DAA/PMT, proof level and parent-layer reconstruction, body/transaction identity, exact ordinary Schnorr authorization and storage/compute/transient mass, coinbase/fees, active lane sequence commitment and complete indexed UTXO state/MuHash per child. Native continuation 321..1052 is 732 actual child transitions, 732 own ordinary transaction checks, 2,202 accepted source evaluations without declines. 395 new rows after657: 395 own checks, 1,219 accepted source evaluations, 51 own nonzero storage-mass transactions. Independent Python complete original root calculation verifies all 1,053 roots, 841 unique genuine signature witnesses, 2,498 accepted source evaluations and zero declines.

| Original row (selected parent) | Referenced pruning transition | Accepted-state UTXOs | Original exact UTXO commitment |
|---|---|---:|---|
|657 (655)|0→206|1,096|`4e0128e59495feac9b205387e94090c0420437e64c59df158597cb66032e9d85`|
|855 (849)|206→402|1,488|`4f4dee1193ac6c1fda8a6a2bace3ca7aebfe91c1212adcfb32291b9a0c291d3c`|
|1052 (1051)|402→602|1,885|`b9e4b1265cfdb2b1f12c8213d48b714991bb437dcd4f87379a9f2032399eca06`|

Each new first source appearance is independently checked from exact sealed header history. (Sibling references explicitly do not imply another advancement.) Original ordered next points [402]/[602], pointed history [0,206,402]/[0,206,402,602]; source row accepted body root, sequence and exact typed-state digest and referenced pruning point's separate rooted state receipt bind into the diagnostic result. Row855 sequence `494e653e15b90cc084e5003e9643849e835fc65add9587ee0112b40a2725a42d`; row1052 sequence `b604c2fd4664f72a2a42924709a8fafe45c526dff291fc17f605ee2a49eb5ee9`. Independently full root-rebind at prior 402/602/645/657 plus new 855/1052. Point402 snapshot 587 exact rows and point602 snapshot 987 rows unchanged, with correctly validated history/segments. Prior 641/645 storage mass witness and exact preceding point657 also retested.

## Public native staged API

`kaspa.archive_later_pruning.replay(seed,source1052,headers1200)->Result<Proof,Error>` issues only exact known offline proof. `frames`, `at`, `context_at`, `state_rows`, `snapshot`, `summary`, `snapshot_rows`, `original_spend641`, `child645`, `first_advance` (row657), new `advance_at(proof,headers,row)` (exact first row855 or1052 only) from `advances.blood`. The latter recomputes historical pointed progression and binds independently root-validated state of that source header and its referenced point; returns a diagnostic `LaterAdvanceReceipt`, not a live adoption authority. Row657 earlier first-advance retains the prior API; separate earlier point206 body-authority module contains complete original early snapshot (no claim this replay exposes historical state rows before220). `request_network_adoption` remains always refused. No current TN10 predecessor authority is fabricated.

## Exact source and reproduction

`generate.py` is an independent original source oracle (same prior audited separate Python arithmetic/crypto implementation; not Blood output asserted as golden). `python materialize.py` restores only the two exact raw generated source/receipt files, absent-only, from verified deterministic gzip mtime0 Base64 ASCII checkpoints:
- `source-fixture.blood.native` 2,295,779 bytes, SHA256 `19295e4bf17ffa4e58afb00104cdfd0e8b488452e3db08664387dd520bdddf6e`.
- `source-receipt.json` 1,066,192 bytes, SHA256 `f4f6c00893e6a35b091a0d4e6726d3d8fbd591e8d0af4c38bed67627ab9076e7`.

Original raw files may be omitted from source distribution. `python materialize.py --verify-only` verifies without writing. Refuses existing different bytes or nonregular paths. After materialization `python generate.py --check --fixture /temporary/source-fixture.blood.native` verifies exact receipt, identity and merge rosters and regenerates exact canonical fixture. Shared engine expected source hashes in generated receipt; source/receipt checkpoint chunk limits 512KiB ASCII. Native runner also materializes previous exact archived header fixture.

Run `ENGINE=vm bash run_tests.sh`, `ENGINE=native bash run_tests.sh`, or `ENGINE=privacy bash run_tests.sh` with Blood0.0.22 and native Clang/LLD19.1.7 offline. Set TMPDIR to workspace scratch. VM exercises real small original source context and corrupt header; full original 1053 context and sequence/body continuity is native (not a VM success claim). Separate package privacy denial tests for proof/snapshot/adoption constructors. For exact observed results consult `verification.log`.

Limits: only exact known bounded all-blue original source roster, fixture custom settings, original one-input supported script/transaction classes. No generic full current archival bootstrap, MLS proof authentication, physical pruning, network adoption or current chain authority.
