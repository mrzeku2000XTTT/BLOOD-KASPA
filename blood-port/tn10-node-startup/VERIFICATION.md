# Final actual native startup/recovery verification

Blood 0.0.22 verified source-only staged workspace + clang19.
Final check/lint0, VM 1/1, native release 2/2. Independent single-chunk
Python BLAKE3 validated against known empty hash and reproduced
actual pristine genesis checkpoint SHA256
`365653d56d5e09e1c6596b531a46806d95abfe6006a945dae7923d978e7e5907`.
Eight independent lifecycle-marker hashes matched exact real genesis
and existing sync/candidate manifests.

Native lifecycle test verified real original genesis capture + local
proof, pristine existing checkpoint disk bytes, genesis-only readiness,
actual sync to staged source row7, clean shutdown, clean restart,
candidate-ahead interruption injection (restore previous sync pointer
after real candidate catalogue commit), read-only and shutdown
refusal, actual unclean recovery via prior immutable intent, exact
observed current candidate query with WriteBlocked, stale epoch
refusal, corrupt genesis and marker refusal, unexpected phase drift
after clean seal refusal. The existing sync module independently
proved this exact cross-pointer interruption with real SIGKILL.

The standalone actual Blood-native lifecycle executable built and
passed a second distinct real process crash test:

```
ok: built kaspa.tn10_node_startup.main
SIGKILL with open lifecycle at old generation; newer verified sync and exact genesis remain
Fresh process proves descendant generation, reopens unclean epoch, then records exact clean shutdown
Second fresh process verifies clean marker, exact local genesis and read-only partial query
```

The private spawned child had an open lifecycle seal at original
sync generation0, genuinely advanced synced candidate evidence to
generation1, then was killed at a known stable boundary. Actual
old seal, newer sync pointer and exact original genesis image were
verified independently before/after kill. A fresh process verified
immutable descendant and opened epoch2 as unclean, then wrote exact
clean shutdown. A second fresh process validated read-only readiness
and genuine current candidate WriteBlocked. No listener/network start
or current accepted status/UTXO changes.

Cross-package authority privacy: all nonpublic startup helpers explicitly
`priv fn`. Separate external package probes for the lifecycle
`marker` and authority View `view` constructors both refused
`unbound_name`; `test.sh privacy` succeeds only on those refusals.
Final full native and VM test logs:

```
ok: check
ok: 0 lint findings
ok listed=0 picked=1 executed=1 passed=1 failed=0 skipped=0 refused=0

native local genesis startup clean marker unclean recovery and current candidate query without authority PASS
vm exact configured genesis checkpoint and clean marker shape PASS
ok listed=0 picked=2 executed=2 passed=2 failed=0 skipped=0 refused=0
```

Only known stable-process-kill boundaries, not physical arbitrary
power-cut certification. Earlier modules unchanged except separately
audited privacy patches authorized by root. No live peers or keys,
funds or publication.
