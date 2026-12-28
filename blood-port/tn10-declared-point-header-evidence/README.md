# Declared Testnet-10 pruning-point header evidence

Assignment BK-GROK-002. Base `fe7a254ec6550acf9c0bf28bcea7225f5b34734f`.

This package records public read-only responses for the declared point `640d362f902a8e47d751f41114261adf63347495ca829e9324a64de54d7177a5` and the first parent hash returned with that point. It does not open a peer connection, write current state, or treat a retrieved header as sync authority.

## What was retrieved

`GET https://api-tn10.kaspa.org/blocks/640d362f902a8e47d751f41114261adf63347495ca829e9324a64de54d7177a5?includeTransactions=false` returned HTTP 200 on Sat, 26 Dec 2026 03:57:02 GMT. The same call for the first returned parent `1d2aa58b52950f8e2acdeff85bb70abf9deadd8781d67d53bf9cb4b8408ccbe3` returned HTTP 200 on Sat, 26 Dec 2026 03:57:03 GMT. `GET /info/blockdag` at that time named the network `kaspa-testnet-10` and named a different pruning point, `05ca329e6f1b602a89eed1084e607dae3c4bd7277688c8d3491cad7cebba0075`.

The point response includes version, three roots, timestamp, bits, nonce, DAA score, blue work, blue score, one parent level with three hashes, and its own pruning-point field `dcb78da0e10a7e228a3a87b67f790db30d381700ef041d2b450d5520547f2a23`. Transactions are null. No SMT metadata and no pruning proof are present. The parent's `acceptedIdMerkleRoot` is present as a header field. That field is not an authenticated processing sequence.

## Canonical hash

Pinned Rusty Kaspa `2607c4629fe3eddad4e957247c6955358fc96e04` hashes a header by writing every expanded parent level (`consensus/core/src/hashing/header.rs`). `Header::direct_parents` is level 0 (`consensus/core/src/header.rs`). The independent check is CPython `hashlib.blake2b(preimage, digest_size=32, key=b"BlockHash")`.

The single-block response has one parent level. Hashing that partial preimage does not reproduce `640d362f…` or the parent id. The same function does reproduce the id when all levels are present:

- The existing public corpus block `8fd74661768b785833da64364a6091a2415d3c925c97a544f0c88ee9e0a33860` has 61 parent levels and its canonical hash matches.
- A fresh `GET /blocks/{that id}` returns one parent level, and that partial preimage does not match.
- A fresh forward list for current tip `395c91a24e3c8257fc0486093d3e79df60ccb7d52d61857723fc24791b140687` returned 61 levels and the canonical hash matches. That tip is not the assigned point. The full list body was not committed. Its response SHA-256 is `7551a54490bd49c8d5afc8abc54876439dff4418af45967bd31de246a39375d8`. The parsed first block is `responses/control-tip.json`.

`GET /blocks?lowHash=640d362f…&includeBlocks=true&includeTransactions=false` and the same call for the parent both returned an empty block list. `includeColor=true` added a color field and no parent levels. `GET /blocks-from-bluescore?blueScore=644976002` returned the same one-level point body.

The first returned parent hash equals the parent response id. For this point, `selectedParentHash` equals that first hash. For the parent block, `selectedParentHash` is `82bef026d033829ec01879f9285e2597c71dd617b3c7270b13a13b017a783f0f`, which is not its first returned parent `063540b772103c675b91434575b8661a6ddfa70fcae0c654b7b5036c613828f1`. Those are response fields. They are not a proof of the consensus parent vector, because the higher levels required by the header hash are absent.

## Still missing

Higher parent levels for the point and the parent. A canonical recomputation of either id. The header for `dcb78da0…`. SMT metadata, a pruning proof, transaction bodies, and any authenticated processing predecessor, trusted DAA, or selected-tip context. Current adoption stays false.

## Reproduce

From this directory, with Python 3.13:

`python verify.py`

With Blood 0.0.22, `BLOOD_TOOLCHAIN_AUTO=0`, `BLOOD_OFFLINE=1`, and `BLOOD_NO_VERDICT_CACHE=1`:

`blood check`

`blood lint`

`blood test --engine vm`

`blood test --engine native --release`
