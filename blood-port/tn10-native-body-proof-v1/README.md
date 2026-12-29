# Versioned isolated body-proof overlay

BK-GROK-035. Canonical `blood-port/tn10-native-node` stays at main
`7ba47b7abc92f364fa3dc90351add0efe8fe5a37`. Frozen PR 243 is not edited.

`entry.blood` is the frozen hash-query entry plus the `body-proof`
dispatch and help suffix. `hash_query.blood` and
`hash_query_tests.blood` are the frozen bytes. `body_proof.blood`
reads the existing `row` candidate. It requires an accepted isolated
body whose block id matches the row, and it emits the root, digest,
identity vectors, and input reference count. It does not emit raw
references or a UTXO set. `isolatedOnly` is true. Accepted-past,
current, and admission stay false. The existing row JSON is unchanged.

`STAGE.txt` is the scratch replacement and three additions. `test.sh`
line 113 does not copy this directory. `smoke.py.diff` is unapplied and
keeps the frozen hash checks. Package `test_caps` stay `[.Fs,.Env]`.
Tests are UNRUN. Runtime is HOLD. This is not a GetBlock RPC.
