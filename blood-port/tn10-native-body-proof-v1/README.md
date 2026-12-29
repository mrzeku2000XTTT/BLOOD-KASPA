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

`STAGE.txt` is the scratch replacement and four additions. `test.sh`
line 113 does not copy this directory. `smoke.py.diff` is unapplied and
keeps the frozen hash checks. Before ingest, `body-proof` reports
`No recovered current evidence`. A non-numeric row is `Invalid row`.
After revision 6, an unknown row is `Current row unavailable`. A row
without an accepted isolated body is `Isolated body unavailable`.
The reviewed public row 8, native row 2, pins root
`dae2e2b1f9eb9ccc7406660f302e3b1e659dfd3bb1aaeb58beb31e3c81ff6b1e`,
digest `fe3f2e1b9128c0f155c5754e460618363fdb2b9a32de42ffb9a86372297e0fc0`,
one identity pair, and input reference count 0. Rows 0..2 are original
isolated rows 6..8, so this fixture has no no-body row. The Joined
original251 fixture is not invented. Package `test_caps` stay
`[.Fs,.Env]`. The unapplied smoke delta pins fixture-manifest.json blob
cbaec29d005b550d8e93c2610c08263d0d08e6b1 lines 879-892. Original row 8
is native row 2. Root and full hash are
dae2e2b1f9eb9ccc7406660f302e3b1e659dfd3bb1aaeb58beb31e3c81ff6b1e.
Body digest is fe3f2e1b9128c0f155c5754e460618363fdb2b9a32de42ffb9a86372297e0fc0.
Transaction id is 9f5a2d591191b933a6a4e6a05ef9fc68c0bbfc3f3f3346005028dcb50f32bfb4.
Count is 1. Reference count is 0. The bodyless refusal branch is
uninstantiated. The completed small fixture has no bodyless row.
Tests are UNRUN. Runtime is HOLD. This is not a GetBlock RPC.
