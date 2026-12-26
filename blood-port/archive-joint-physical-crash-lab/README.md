# Actual native joint physical pointer crash lab

**Offline, test-only physical storage regression.** This additive laboratory uses the exact original Custom450 Devnet archive (skip-PoW scope), not a current Kaspa state import. Prior `archive-full-selected-chain-map` already independently verified the actual full Blood native 5,000-row replay, sealed transition/chain authority, typed selected-chain map and original UTXO root, and the six actual commits. Here we target process-death durability without repeating that expensive consensus replay. No `Proof`, `ChainPlan`, `Witness`, active-current capability or consensus admission is fabricated or minted.

## Source and physical checks

`export.py` invokes the existing independently pinned original-archive Python reconstruction for 803 original source rows. It verifies all existing independent checkpoint receipts, then generates exact physical content objects from those actual source rows. All expected bytes/hashes are pinned by `oracle.json`: the existing immutable A/B UTXO shards and forward/reverse selected map pages, their WAL old/new images (`KBBREDO1`), old-format UTXO-only `KBBIDX64` manifests (3,136 bytes), and joint `KBCHMAP1` manifests (5,008 bytes). 251 unique original physical objects, six generations, no synthetic checkpoint.

`stage.py` stages exact frozen prior full type-state and selected-chain map sources (123 Blood files), adds only private test lab code to the staged copy and extracts the prior real typed `chain_activate` stable pointer write to one private `chain_publish_pointer` helper in that copy. The typed path retains its original semantic chain-load gate before invoking the helper. The test-only raw path calls that exact same stable write helper after independent fixture checks. No former source package or public CLI changed. This is a test executable with explicitly scoped raw oracle arguments, not a production writer or typed authority bridge. The previously verified real typed code used this same filesystem call inline; this test does not rerun its full typed consensus replay.

`lab.blood` uses the existing Blood physical parsers, original immutable stable writer, redo recovery and physical row codecs. Before publication it validates exact independent full joint/state descriptor pins, page object/image lengths and checksums, predecessor old image links, all rederived physical UTXO rows by MuHash, and exact selected forward/reverse map keys and highest index. It writes unchanged prior stage order: UTXO objects, immutable UTXO-only manifest without pointer, map objects, immutable joint manifest, then the single shared stable active pointer write. No raw selection of arbitrary candidate records is allowed: only six exact fixed source-derived checkpoint fixtures.

## Actual native process-death checks

Real Linux isolated subprocesses with only `lo` (loopback), actual Blood0.0.22 native executable. The harness verifies all actual files byte-for-byte against the independent input objects and each full generation's expected tree. It sends real SIGKILL at two controlled blocked-input barriers after stable immutable writes:

1. After the first changed map page of the map-only row692→691 sibling change. Old row692 and root remain exactly active. The partial successor fails closed. Fresh native publication resumes to row691 (same UTXO root but distinct map pointer).
2. After all changed mixed UTXO/map objects and immutable manifests for row691→695 are staged, but **before** joint pointer publication. Old row691 is still exact, complete orphan is not active, and fresh native publication resumes to row695.

Then immutable reference generations, inverses, and a subsequent real state advance are verified: `692→691→695→691→692→802`. Fresh native recovery at every generation, idempotent repeated publication, stale earlier equal-root or lower generation refusal, valid reverse legacy-format UTXO-only pointer collision refusal (raw physical path), corrupted actual map, missing actual UTXO redo and wrong original fixture source all tested. Current-mode flag rejected. 30 actual native subprocess checks including 2 SIGKILL, exact 252 final files, all 251 input objects unchanged. See `VERIFICATION.json`. Prior actual typed same-prefix legacy reopen/init/commit refusal remains in `archive-full-selected-chain-map/VERIFICATION.json`; this new raw physical test covers the reverse format collision without pretending it issued typed authority.

This demonstrates controlled process-kill recovery strictly **between stable writes** and one joint metadata pointer. It is not an assertion of power-loss behavior, torn writes inside `write_durable`, concurrent multiwriter linearizability, unbounded production DB or external current consensus correctness. The old and new output prefixes are isolated fresh scratch paths; no live state touched. VM cannot prove native SIGKILL/filesystem durability, so physical checks intentionally use native and not a simulated filesystem. Compiler check/lint0, and four external private helper/compiler denials (including same namespace).

## Reproduce

Use verified Blood0.0.22 with native Clang/LLVM19 in PATH and absolute BLOOD_CC, Linux unshare support, and a private work location; the runner stages pinned previous sources and reconstructs exact original source fixture bytes. No full archive Blood Proof replay, network peer, signing, funds or external communication.

```
BLOOD=/path/to/blood WORKDIR=/private/disk/work ./test.sh
```

`SOURCE-SHA256.txt` pins upstream local archive packages used to build the laboratory; `STAGED-SHA256.txt` records the exact 123 independently restaged native Blood sources, and `PACKAGE-SHA256.txt` covers this package's source and verification receipt.
