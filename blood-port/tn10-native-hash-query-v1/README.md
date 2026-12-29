# Versioned native hash-query overlay

BK-GROK-034-R2. Canonical `entry.blood`, `README.md`, `SOURCE-SHA256.txt`,
`smoke.py`, `package.blood`, and `test.sh` stay at their
`8ee3e68ba7084dde39b100141f1ffeb3b6b54ae6` bytes.

`entry.blood` in this directory is the prospective scratch replacement,
hash `216cd62232486403404a5e86fcd26561b3dae56326e7f9a574e4f383b3a8813a`.
Its only differences from canonical
`ab7a38a8447a876e0f812a0bb7da73c45d931e6cc640bd25934b28f365c491d2` are the
`hash` dispatch and the help suffix. `STAGE.txt` replaces that file in
scratch and adds `hash_query.blood` and `hash_query_tests.blood`. The
canonical wildcard does not do those three copies.

`smoke.py.diff` is the unapplied delta at the existing init refusal and
after the row-2 asserts. Lowercase and uppercase target queries each
expect one JSON object, equal to the row object through `cmd()`. That is
semantic JSON equality, not a raw stdout witness. Refusals expect the
existing `eprintln` text. No detached snapshot is constructed.

Package `test_caps` stay `[.Fs,.Env]`. Tests are UNRUN. Runtime is HOLD.
This is not a GetBlock RPC.
