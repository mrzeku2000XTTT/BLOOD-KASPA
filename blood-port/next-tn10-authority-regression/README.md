# TN10 unified authority cross-generation regression

Tests the actual combined native proof-progression entrypoint against two genuine persisted candidate generations, not synthetic admitted blocks. The local authenticated genesis remains the only accepted history. No Rust daemon or SDK is part of the runtime under test.

The previous exact 24-header capture's independently pinned source, candidate target and generation ledger are in `tn10-public-capture24-adapter/fixture-manifest.json`. `prepare.py` uses an existing native acquisition executable to reproduce generation 1 (19 visible rows and one isolated body); generation 7 is the separately verified final 24-row state from the same genuine capture. The prior captured official v11 genesis proof comes from the exact offline fixture built by `next-tn10-authority-integration/fixture.py`.

## Negative controls

- Feed one valid older active pointer at a time into the otherwise coherent later store: sync-active marker, catalog active manifest, lifecycle marker. These are actual older records with valid original hashes; unlike random corruption, they correspond to a genuine prior generation. The combined proof-progress, request, terminal and candidate-review entrypoints must all refuse each mixed generation.
- Keep the later active state and substitute a valid older lookahead source pin from the very same outer roster. A valid pin is not the active persisted source.
- On the later active state, deliberately construct a syntactically valid unclean *ancestor* lifecycle marker (only clean flag and required checksum changed). Recovery inspection can recognize ancestry; clean-authority proof progression/request and candidate-review must not permit it.
- Cross present a separately verified actual 32-header roster with its correct outer SHA and its own valid lookahead. It is not the current 24-row persisted authority.
- Independently parse the genuine roster and recompute each header hash. A real header visible only after the 19→24 expansion is allowed as a later **unadmitted** candidate review, not when merely present in the outer lookahead while the older checkpoint is active.
- Reopen a coherent older snapshot, then roll all three active markers back together while retaining newer immutable data files. A coherent rollback, if readable, must return the old generation, old evidence pin and explicitly false authority; it is not durable anti-rollback protection. Restore the original active pointers and require identical later receipt.

Each native invocation is bracketed by a digest map of every node state file, including the originals. The harness writes only its own disposable copies or new fixture/control files and requires no changes from read-only commands. It never invokes admission, signing, consensus import, peer exchange, or mainnet.

## Reproduction

Requires the independently built **combined** native executable from `next-tn10-proof-cli-integration`, a hydrated source checkout with the pinned public fixture sources, an existing exact prior 24-row capture directory, its separately produced genesis proof bundle, and protobuf compiler. Do not start a fresh duplicate native compilation for this verification.

    python3 prepare.py /path/to/verified-native-node /path/to/hydrated-source /path/to/capture24 /scratch/older
    python3 verify.py /path/to/combined-native-node /path/to/hydrated-source /scratch/older /path/to/capture24 /path/to/actual-genesis-proof.bin /scratch/qa /scratch/receipt.json --protoc /path/to/protoc

The verified stage remains an explicit offline captured-evidence gate. A complete ordinary pruning proof, authenticated selected history, actual UTXO/SMT state and atomic runtime adoption are still needed for public testnet sync. 

## Measured result and cross-package audit

All 25 actual combined-native CLI calls passed the expected checks: **19 refusals and 6 diagnostic successes**. The two original stores (29 files in the older and 70 in the later) were unchanged. The coherent old-pointer rollback reopened precisely generation 1 with its different candidate review pin; it cannot see the header revealed only by generation 7. Restoring the latest markers reproduces the original exact latest receipt. The valid stale source and the distinct valid 32-row roster were refused. See VERIFICATION.json for observed outputs, actual digests, refusal strings and source audit pins.

The existing DAG code binds source/bundle and opaque local-authority index; it does not create authenticated non-genesis graph state. The transaction context code derives the body from the actual sealed candidate/catalog and refuses to fabricate root-authenticated inputs. The commit bridge separately requires exact lifecycle/generation/catalog pins, the matching candidate and an exact empty-genesis staging image/WAL; it still has no current plan issuer. Those boundaries were audited as source, not passed off as being integrated into this executable. This regression's native execution specifically verifies the combined progression, request, terminal and candidate-review commands.
