# Verified coordinator result

- Rust reference: 2.3.0 commit `2607c4629fe3eddad4e957247c6955358fc96e04`.
- Blood 0.0.22, previously verified Clang19.1.7 native toolchain.
- Independent fixture generator `--check`: PASS.
- Source-only combined workspace `blood check`: PASS.
- `blood lint coordinator`: 0 findings.
- VM: 1/1 actual single-header current isolated body / immutable / blocked
  tests.
- Native (dev): 3/3.
- Native (release): 3/3.
- Native full actual251 header fixed-proof bundle and14 complete selected
  current bodies: 43 transactions, 29 ordinary, 381 references,
  12 actual observed-ancestor signature proof contexts, 369 missing
  occurrences /321 unique outpoints. All 12 original digests, producer
  block/tx IDs, amount/script and known-answer results match. Five
  complete occurrences (two distinct original txs) match prior
  independent fee317600 and storage631/319. Own declared accepted-past
  and conditional selected-parent roots match separately. All251
  current block write gates remain blocked; no current authority.
- Native strict relay original row8→[7,8] exact independently pinned
  expansion; invalid wire/root/pin failures retain old candidate/route,
  stable ID migration retains canonical body hash; actual next row6
  staged with new route but not marked visible. Initial/reopened
  catalog rev0 2 evidence items; committed/reopened rev1 4 evidence
  items (three body-isolated provenance objects and one pre-rebind
  routed object). Wrong or incomplete candidate set and stale old
  source refuse. Both current gate reports remain blocked; no current
  active UTXO.
- Selected pipeline body identity pin:
  `6615855ed9ea0b3e493f2939918c58f6e5089d885f9c647806cf64ad5eccbfef`.
- Selected joined requirement pin:
  `8da79cbb63225ed717ccbff8d69607ca992c7c0935b4edad4e2b85460755b1b4`.
- Source SHA-256:
  `4bcf790c993aac6cd087414ab003c1d50b44e034f91a29eb14bef1dd2eb05bda`.
- Fixture manifest SHA-256:
  `b4a1d50b1205d06502600cf265ea1bc81cfa67f637ca905f510aa87c7c57fdbf`.

No network transmissions; no private keys, signing, mining or token
movement. Current 251-header pool is partial and no active current
accepted-past state or complete predecessor/DAA/PMT/pruning/sequence
authority is available. These checks prove integration of real bounded
evidence, not current consensus acceptance.
