# Verified results

Toolchain: pinned official Blood 0.0.22 (#22a8a91f), private staged Clang
19.1.7, offline source-only common dependency workspace, disk-backed
TMPDIR, no verdict cache, no changes to prior packages. Duplicate source
copies are checked for byte identity, and only temporary dependency
manifests are adapted to common names.

Final commands:
- `python generate.py --check`: passed, including both prior fixture
  generators and independent Python status/snapshot/intent encoding.
- `blood check`: passed.
- `blood test --engine vm -k "vm "`: **5/5 passed**, no refusals.
- `blood test --engine native --dev --timeout 120`: **7/7 passed**.
- `blood test --engine native --release --timeout 120`: **7/7 passed**.
- `blood lint`: **0 findings**.

The five VM tests cover the exact canonical portable intent with
independent length/digest/bytes and malformed input refusal; exact
three independent physical image/UTXO witness/status generations;
strict current-codec refusal of a physically valid legacy row;
independent offline authorization and intended byte-digest binding;
and missing later coinbase authority after first genuine signature,
without producing a private plan. Both actual end-to-end two-signature
durable service tests run native; prior chain/persistence documented
the unchanged 64 MiB VM byte-work cap for positive combined replay.

Public historical transaction witnesses, their original signatures and
artificial later context constraints are the prior independently checked
fixture (source gzip SHA-256
`f372adb0ff1869fcd11f458ca1a034fe7f76c5d2ca9f0b699ae43e43307b1055`).
The second spend consumes first output. Source IDs and accepted order
authority are synthetic external claims, not actual authenticated current
network state. Root at checkpoint 0
`5ed0f9def527670e8f06c83e629cf34a70b3beb1f2c466180221a12c11c11b54`
transitions through intermediate root
`19ca221a8f9b696053c52ca6718da8f69ebd9d28b49387b96dd6ffc94bea6cca`
to final
`109d7191f87b214adbe8ab850a10126180b542ec8166239afd5db579cee2e4f3`.

Actual native verified end-to-end service creates two files only after
correct root verification, writes canonical portable intent durably in
the test's private TempDir before submitting, and on each fresh callable
invocation reads retained intent bytes and reinstates independent digest
binding. Actual original signature pair passes the context/chain
pipeline and is applied as one WAL frame. Independent clean reopen
reconstructs logical rows from physical snapshot using codecs without a
retained in-memory witness. Exact replay retry returns same state bytes
and does not change disk WAL. Unapproved inverse refuses without changes.
Approved inverse regenerates and checks original actual chain, restores
root and local receipt at fresh revision 2, produces second WAL frame,
and reopens with same independent canonical status. Exact inverse retry
leaves the WAL unchanged; stale forward replay after inverse rejects.
A separate native test verifies modified intent bytes with original
authorized digest and a wrong expected later root (even using an exact
digest of that deliberately altered intent) both refuse with **both
files byte-for-byte unchanged**, and clean reopen stays initial.

Independent exact calculated outputs (also in fixture-manifest.json):

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| original physical snapshot (revision 0) | 429 | `4b992dd8fb1a54dd7eb42edfec70d3cb9443799022eaf8476bd1c953cea19615` |
| final physical snapshot (revision 1) | 1639 | `491587afb86eeef9a5a264850b0ef94bdb6bbb4b5a6fc976c0c190dd471632d5` |
| inverse physical snapshot (revision 2) | 429 | `8cfb5731421dd8ae710e00b4b5f1cbd86d1a4672ef36aefbaac952c762858f89` |
| exact original intent | 1775 | `18bff506b71de467a1aaa4c977088785b12cfa57aaf1adf5eef46ad06e07b7e3` |
| initial status | 280 | `2b28dbb25bf0e39d33b2af057b7b6a91024c1b7531882d40c92d3f88abb5d257` |
| final status | 1098 | `d1a65cefa4241d2d4c10a58464ae47275f73d8d43f9c0189a8c15e7762a073d0` |
| inverse status | 280 | `fbb980c3dccd9588f3d746eb372952a68050049ec11ed39a6c5e4b210cac8653` |

Actual expected domain-separated intent digest:
`dcc0871a862f4d8ee77d3ab48f150996e530e92b675856252444dfd4bc36bba3`.
All canonical status bytes declare OfflineClaimOnly, not accepted
block or independent full chain authority. No network/peer, external
authentication provider, live funds or signing. Prior journal bounds and
single-writer/durable retention contract remain.
