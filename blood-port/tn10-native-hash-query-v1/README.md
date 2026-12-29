# Versioned native hash-query overlay (source only)

Assignment BK-GROK-034-R1. The canonical files
`blood-port/tn10-native-node/entry.blood`, `README.md`, and
`SOURCE-SHA256.txt` are restored to their bytes at
`8ee3e68ba7084dde39b100141f1ffeb3b6b54ae6`. The hash caller is this
overlay, not an in-place edit.

`hash_query.blood` still calls the existing startup `candidate` owner
and the existing `row` result, then emits the existing `candidate_json`.
A 64-character hex id is required, either case, with no prefix or
whitespace. Genesis-only, unknown, foreign, and detached lookups fail
closed. Nothing is written.

`kaspa.nodecli.decode_hex` is not imported. That package depends on
header, proof-of-work, and ghostdag. The pinned Rusty Kaspa 2.3.0
`service.rs` GetBlock lines 524-532 and `hashes` `lib.rs` lines 157-165
were not re-fetched. This is not a GetBlock RPC and not consensus parity.

`test.sh` line 113 copies only `tn10-native-node/*.blood`. This directory
is outside that wildcard, so the current launcher does not stage it.
`STAGE.txt` names the prospective adds. It is not applied. Package
`test_caps` stay `[.Fs,.Env]`. They are not widened with `.Stdio`.

`hash_query_tests.blood` checks decode and a real genesis-only
`NoProgress` refusal. It does not call `query_hash_command` or ingest.
`smoke-hash-acceptance.py` is an uncalled successor of the existing
`smoke.py` subprocess owner for public target
`7c5de0d41b43cad54969d76a1cca09430ea838dfb6a02251f570d5451cf7e577`.
It is not a runner, and `smoke.py` is unchanged. The existing CLI text
does not expose a separate detached error string; the owner returns
`UnknownRow` when the startup row does not bind. No fake Snapshot is
constructed.

No existing startup or `row` function body was modified. Fresh runtime
compatibility remains unverified. That is not a proof of no semantic
regression. Tests are UNRUN. Runtime is HOLD.
