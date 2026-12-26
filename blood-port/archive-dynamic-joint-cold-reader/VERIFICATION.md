# Verified actual native cold scope6 reader

- Exact Blood 0.0.22 native release binary SHA-256
  `5150f1b442a937d452fcaec111c351f415feabdd5ad4a91e949797f3cbf08283`
  (not shipped), strict fresh 391 staged source files
  `85e4ca627bdbda2c30198ff7c2aadd496a200aa7ae28a3df57f388b7ae895fe4`.
- Check passed. Zero lint warnings/errors (3 inherited graph style advice).
  New numeric original checkpoint-key sort and UTXO diff control passed
  VM 1/1 and native 1/1. Ten external compiler denials: sealed cold
  evidence and same-namespace proof fields, private cold proof issuer,
  old live proof issuer absent, type-incompatible actual Acquired,
  candidate writer absent, joint seed/commit absent, private physical
  state fields and current authority literal.
- **29 fresh native offline process tests passed** in 58.052 s (6 positive,
  23 negative). The 59 positive queries include every physical UTXO row
  203/422/203 and every selected-chain map entry 69/109/69 in the three
  actual committed generations. Original selected row320 exists only at
  historical high generation; local companion row319 absent from every
  selected chain. Verified two-way lookup and full selected/UTXO pages,
  missing outpoint/ID, empty pages and exact historical active pins.
- Exact original physical root and independently recomputed
  `BHARCHCP1` checkpoint digest from physical canonical UTXO values,
  two-way selected map pages and complete actual inverse restoration
  confirmed by both native reader and independent Python physical redo,
  original state reconstruction and MuHash oracles. The change was
  11 removed/230 added then exact reverse. All actual 157 candidate
  files and 156 scope6 files compare unchanged byte-for-byte.
- Actual 108-file historical high copy and 78-file unpublished successor
  copy correctly select their exact historic active pointer. Cold final
  active repeat exact. Negative cases reject historical request as active,
  wrong candidate/active/joint/state/checkpoint pins, stale valid pointer,
  unpublished high, incomplete candidate, corrupt candidate received body,
  missing candidate history, corrupt map page, missing older map page,
  corrupt older UTXO object and joint manifest, same-byte symlink map page,
  wrong independent local history or original row319, malformed/oversized
  tape, explicit current mode, and later invalid chain or UTXO page with
  no partial JSON output. Every tested file and source byte unchanged.
- `PROVENANCE-VERIFICATION.json` checks exact reconstructed 146 stored raw
  application envelopes against **three** independent actual native
  recorded captures: dynamic discovery, dynamic archival acceptance,
  and actual scope6 joint writer. Compares all actual 156 file SHA-256s
  to prior real scope6 inverse and cold-inverse writer cases, plus
  exact earlier independent physical receipt. No generated positive store,
  no newly received network claim.

Prior actual writer completed one supervised kill/recovery and deliberate
inverse. This reader performs no state change; no current-state or spendability
authority.
