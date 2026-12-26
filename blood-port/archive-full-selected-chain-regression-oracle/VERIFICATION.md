# Independent oracle verification

- Original archive reconstruction: **803/803 roots** from real archived rows0..802, original header/body checks and targeted archived signatures via pinned existing reconstruction. Scope Custom450, skip-PoW.
- Exact PR2 fixture cross-check: 6144-byte original extension, three linked UTXO manifests, unpaged forward/reverse selected-chain object hashes, changed state shards all matched. The independent new paged map oracle derives 104 page descriptors for each actual route point and six 5008-byte joint manifest pins. Last chain has 268 selected indices (three forward pages).
- Existing full native replay receipt `c35890da9251bfd124fb30cf6ed1ba7f9045db09db949ca6319aad2d4968050e`: matched block ID, original root and sequence, count, selected parent for all six route checkpoints; retained row802 typed state digest matched `6b7da50564d820a93ebd7206609dc5e5fc2dd93403fcf772d0d833dbb38b67b0`.
- Isolated Blood workspace containing only this package, pinned Blood 0.0.22 / native Linux Clang19, no network. Exact results: `blood check oracle`: pass. `blood lint oracle`: zero. `blood test oracle --engine native --release --timeout 600`: 3 selected, 3 executed, 3 passed, 0 failed/skipped/refused. `blood test oracle --engine vm -k "actual archive targeted route" --timeout 120`: 1 selected, 1 executed, 1 passed, 0 failed/skipped/refused. Native covers full generated fixture parse. Other two large tests not attempted VM.
- Fresh Python checked (without --generate) exact source-receipt.json.gz.b64 `ab9b3be055c83a5262b52ef3c0402c15dee885c68084d66e8e8308879d2a3a49`, expected.blood `ba950068a55375d43d6ad6ee358a468f9dd83fbd6cb093dc7d40d482961e1329`, receipt-pin.json `7b3e0720cab836a8e1846b2853624382ba2d60b0865efcd6d2e93923d4c163c3`.
- The six KBCHMAP1 joint expected generation SHA256 values:
  0. 6343af0a5dc9abac67415cf7c6f95bcbfd126929f181d25cf1cca9ebed196615
  1. 14e437403d532c47d00e4f8a3b7af9bf0e789fb48d7fa958759e03c78884900e
  2. ca865aadc224908560e910f49a6ad67c02c09a15507e7f3f69d196f1ca455604
  3. 51723edd7a58924d9aa3d849996eb02a81ba3a7b1c91f8188446e42407f3461a
  4. 7f5b9830c961b68be6248ce2afce93596cb65e46eafdd8fc0ac77c2022acf0db
  5. 0b88c125d9e407c28ebcbbfc88aa14ffd0663141fc70746b3631d26127a72d57

Current TN10 admission is not tested or granted. No private material, sign, mining, live funds, public peers, or current marker writes. Native persistent map/index integration must be separately exercised against these expected values and sealed original proof.
