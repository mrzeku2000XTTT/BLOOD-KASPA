# Actual native integration and extended observed-source receipts

Blood 0.0.22, pinned staged clang19; actual native production CLI and separate fixture-only native writer built successfully. Whole staged source check succeeded and lint zero findings. Earlier overlapping compiler processes were killed by the shared OS resource limit (137), not represented as passed; trimmed redundant query test-only full-source fixture and retried one heavy build. Final actual build and CLI/restart suite succeeded.

Independent fixture generator verified original observed canonical block identities, original full transaction preimages / Merkle roots, exact source-subset pins and original independently captured source receipts. New protobuf response envelopes are reconstructed from those original headers/body data using exact official proto schemas, with explicitly generated dry-run route metadata. Schema SHA256 messages.proto d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3 and p2p.proto 6d372d73c5b4148b6ff8bfce8967135e03807e660efe295815dee93397bfc4c4; included under same ISC license. No live capture or nonce search. Independent fixture-manifest SHA256 6a898795b4abde56d9e63880693a40c2b187a6ec9580961a11c7e5cae5ebc034, exact dependency pin retained for multi-route acquisition module.

## Actual private native CLI / SIGKILL / fresh processes
1. Actual configured native-node lifecycle initialized with existing genesis capture and proof; shared native sync/candidate paths and original 64-shard archival store. Current observed acquisition and coherent global marker advanced generations0..8 through the **existing durable coordinator/acquisition APIs** and actual original reconstructed route receipts. Each persisted current generation digest, source/status/order/route fields, exact catalog digest and atomic global selection digest/index digest matched the independent fixture oracle. Both distinct pending routes403/404 (original rows4/5) saved in the actual old source [6,7,8].
2. A separately built production native CLI opened the real native node's lifecycle, exact original startup/query Snapshot and coherent catalog, reporting those two staged receipts; the Python supervisor compared SHA256 of all private fixture files before/after the CLI and verified no writes. The supervisor SIGKILLed only its own blocked private fixture writer and verified all bytes remained exactly as before.
3. Fresh native writer process opened the actual unclean lifecycle, epoch2, reloaded both preserved staged receipts, refused duplicate route receipt and old-route retirement, then continued genuine source [4..8], [1..8], [0..8]. Actual direct parent route order: 405 row3,406 row1,407 row2, then original row0 via411 even while four true outside-pool parents were outstanding. Existing durable sync store committed/reopened every generation. Exact all16 sync, catalog and global markers matched independently generated digests. Existing archive selected 6,820 UTXOs (Custom450 historical row5000), not eligible as current TN10. Clean native shutdown saved epoch2.
4. Separate production CLI then independently reloaded final exact native lifecycle, global catalog and current source evidence. It reported nine observed headers and nine original isolated bodies, 103 original input references, 37 distinct partial candidate evidence, 298 combined index evidence, four honest unresolved original external parents on synthetic dry-run routes413–416. Zero current admission, current active UTXO, live network, transmission, or authenticated current history. File SHA comparison again proved no writes. Corrupt exact current global marker refused with nonzero and no misleading status; restored exact bytes and successfully reopened.

Actual test output:
    Native catalog CLI read exact two staged original body receipts while lifecycle open; SIGKILL preserved all bytes.
    Fresh native recovery preserved staged route authority boundary, advanced all nine observed rows, cleanly shut down.
    Separate production native CLI reports exact 298 indexed evidence / 37 current partial / 103 input refs; no writes, zero current admission.
    Corrupted current global selection refused, exact restoration verified.

Final exact independent/current native selection digests:
- Current sync a245cef7201c26bf9fd100f066ab2bd4d5557a50f234f6f4d3795e521fcf8ceb
- Coherent global c993c2137f11166923feb0a2b5f74796c6ce637c8e11e3ce4b31759109978e83

Full independent generation ledger (every row digest matched native stored state):

| Generation | Visible original headers | Partial evidence | Global evidence | Sync SHA256 | Global SHA256 |
|---:|---:|---:|---:|---|---|
| 0 | 1 | 1 | 252 | daaa1a243cf7fdb584258c968958acbbf9830c6e80c8e24a9f81330df9c3edce | 2ad24c8544fc2aff2f4ee4859f378a40cebb57228bcbe931e746959d8d2c0b80 |
| 1 | 1 | 2 | 263 | 542f7a23e4337debc8e1678f44a598705e951e8b95817bd9ff02707a5f4d0df1 | aa319ceb428bc9a45de9de5190132236d51b668d28d7bd9175cae71df6b3a31c |
| 2 | 1 | 3 | 264 | 9381dfd64a0b507bd3b9bf42e9cddd2b61a8c6c2033a96f7a75a2bba7b622d0c | 13f101d3c69bc100af14428179d1716f744b991a0e73d24b0127281d84dc54af |
| 3 | 2 | 5 | 266 | 415e131448952197f2b53fb26e4d00ee866553f082f255a11da28fb321467fa6 | 621cb5ae58677ffb8d0b74ee83fcf3a2a97f6f4eff7c2b4c8af4af5e397cbebe |
| 4 | 2 | 5 | 266 | b9baa07ce639205821d5644b6ea15c1b73f827e01cb6c12ae7310271b69bf101 | b41529b70f690fe3b2d5ac56e64160ec320c7533dbeafb594edd3cde6955ecdb |
| 5 | 2 | 6 | 267 | 2e70e7af848fae23f6525772c4e619580bd8e89d73e616e32c743653f3ab3da2 | ab167488c98f460bccffc3be335fbd25046bf131710271e9c010a37a4d8eac64 |
| 6 | 3 | 9 | 270 | b501abc5214d4cc708f9c25d100df55952f19e2151dabd8060993db24c55577f | 69851a6307589dcdc66c7e0f581fd45fbd345b28a9595011477ecb3fc420e75d |
| 7 | 3 | 10 | 271 | 1d0c70daad37269b36060b8f6b18a701ba3dd469bae7aed6f046739f2f93089e | 49b0ee761675799527d07cdccfc6ab056fb4ec27b234d9d9f603638a9630c4d8 |
| 8 | 3 | 11 | 272 | e434519da45fca16269d42ca59996b0073fb052e30c4025251d3e133576537dc | a2485df4175fa5b21c74d743dd746b2ce6014ba986af75342fad49da907be86b |
| 9 | 5 | 16 | 277 | 1aa52aa1909e7907b3420d5a730e2c9177299b3fa710a9a9159701a3a232337d | 25460a4de77d4cb2f4234c9b5adaab115930cfc642fae9959dbf5ba5e647533a |
| 10 | 5 | 17 | 278 | 2cb92b1fbabb38e29f0f82cdfb6c095423c658d6741d41729165b4db16964b6e | 6f414fb20c1bed69a22889da705742f9af4d1d5bfcef35453d453b69eb953f23 |
| 11 | 5 | 18 | 279 | 61ac09a67e12a2ba096cce3c1d8c7d18ef8f65b4ba7b147d073951605d1ff4a1 | db341a67865fec83d142d13bbb6c9ebcc22d7c3843f38cd9d4cf358f8fc4e57f |
| 12 | 5 | 19 | 280 | c4ab6286aeb5accbf01663162815dbd246552d47f2ace5db457d362fcd86b919 | 784e17ec4d36dc9c5aa32216ec7af551ce65af768924a07595a7bd430ace5680 |
| 13 | 8 | 27 | 288 | 679326bc31ffe3caf69fa29b81f3192ca4020baf4b4e93cfeb1f3895eee72216 | 1b1ea2f444de099ac1dfe0a0c98c4097c0bac590e4810de8a1598da09d04d3a7 |
| 14 | 8 | 28 | 289 | d0ce7ecd34f97f5506499389a6b4034dbba03d198d928cffacf709349e824a33 | e71c1d9ff15d8abffb0f2d19f7c3a2614923dfc2367bf680991e6bd2e3d41d2f |
| 15 | 9 | 37 | 298 | a245cef7201c26bf9fd100f066ab2bd4d5557a50f234f6f4d3795e521fcf8ceb | c993c2137f11166923feb0a2b5f74796c6ce637c8e11e3ce4b31759109978e83 |

Exact source hashes:
8084c505055a55bce0159f32d38db274c39d7bc9c71d054cf765f36dff37660b  package.blood
c5922be609745b01e1b2cb6bdd88b751615722ea004a626b4281feb908c0e6ca  extension.blood
4add7a1a46ba051d757ba507446060aa489ecdd065e133658111505cf7a37443  entry.blood
dae08d359a192185cd644dc9ac21edab516636aa8d5e46e51c611790012fbdb5  fixture_service.blood
b23de89c9817b43c44316c39b779c6e4937fc1cb9d8d2e8cd8524485d254a342  fixture-driver.blood.entry
4e5747ac9111209d184bd9fa54aefccb1741301bb4bb73de3288c05dbf0ae1c4  transition.blood.fixture
ae16db36701eb09c458bda8a90223d01763c67c07d4193c7dc68236747c5ee30  generate.py
6a898795b4abde56d9e63880693a40c2b187a6ec9580961a11c7e5cae5ebc034  fixture-manifest.json
6b5d49f48981f2f56771ff8f6b09b5f219a30e3c4a93e33a32d29c2d2538d6ff  test.sh
9a43f6ed74a0e43a24e994e66bfa28bdcc77c83a91d4f5a14450734a97431ffd  tests.blood
662087b29c7232a5ce9b544a1fddcab02890c2817b12b25bd0990a6e5a940aea  smoke.py
331a2cdd397fd3f507d4374a31d95d263c253f9f2c641cb1a8fe101356f3f6c0  privacy-probe.blood.external
d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3  proto/messages.proto
6d372d73c5b4148b6ff8bfce8967135e03807e660efe295815dee93397bfc4c4  proto/p2p.proto

After resource-trim, actual VM 1/1 passed (one original source fixed proof, exact generation0 phase controls and wrong-route row4 refused). The separate native test-runner duplicate in-memory workload was not re-run after shared resource kills; the stronger native production CLI + private native 16 durable-generation writer/crash/reopen run above passed. No VM full9-row performance claim.

External authority forge test passed: compiler refused privacy_violation: priv struct literal on external construction of native catalog Snapshot. Final source check and zero lint findings confirmed again. The initial privacy harness correctly failed due an insufficient declared test capability ceiling; corrected it to grant only the native package's existing .Fs/.Env/.Stdio ceiling, then observed the actual expected privacy refusal.
