# Final actual verification

Actual Blood 0.0.22, pinned source-only prior packages, native clang19.
Final package check passed, lint 0 findings, VM 2/2, native release
3/3. Native original phase test verified all seven independent
generation, event tape, phase witness, candidate catalog and original
checkpoint identities. Both ordered cross-store interruption boundaries
(intent before candidate change, candidate pointer ahead of sync) were
verified. The actual original row7 staged response was retained on
route400, independently pinned row7/8 expansion produced one conditional
link, committed route401 retired to route402, original row6 (same
canonical body and header, independently rerouted envelope) acquired,
and exact final routes403/404 remain awaiting. Original target row8
preserved; no authenticated history, full numeric window or admission.

Independent native executable also built and passed a real process-kill
test of the delicate two-pointer publication boundary:

```
ok: built kaspa.tn10_sync_progress.main
SIGKILL after candidate manifest advanced, sync pointer old; exact durable intent retained
Fresh process reconciled intent, retired old route 401 and acquired row6 on fresh 402
Second fresh process verified exact 2-link checkpoint, routes 403/404, nine evidence records, no admission
```

The first process committed actual generations 0,1,2, staged durable
generation3 intent, advanced the candidate catalog, stopped before
the sync pointer and was killed by its own private test runner.
The python independent oracle verified both persisted pointer
identities before and after SIGKILL. A fresh process reverified the
independent source pools, detected Ahead, explicitly reconciled
intent, retired stale route and finished genuine next partial
acquisition. Another fresh process independently re-bound all
sources and exact candidate catalogue. No active accepted status or
current state publication. This is controlled interruption at a
known stable boundary, not certification of arbitrary hardware
power loss during runtime write.

Final native:
```
native actual combined progress exact route retirement and cross-catalogue stage recovery PASS
vm actual initial combined partial checkpoint and exact outstanding route PASS
vm malformed event tape and progress pointer refuses before source access PASS
ok listed=0 picked=3 executed=3 passed=3 failed=0 skipped=0 refused=0
```

Final VM:
```
ok: check
ok: 0 lint findings
ok listed=0 picked=2 executed=2 passed=2 failed=0 skipped=0 refused=0
```

No earlier package edits. No live peer, keys, signing, funds,
publication or authentic current consensus claims.

## Explicit cross-package authority privacy audit

All non-public production helpers were changed to explicit `priv fn` (public API and exact fixture bytes unchanged), since Blood 0.0.22 bare functions are externally reachable. Typecheck/lint0 and all positive regressions were rerun. VM2/2, native3/3, cross-pointer SIGKILL/restart passed; finish and publish_candidates refused unbound_name in external privacy probe.

Post-fix production source SHA-256:

```
f5f7faf07d45d8046cf8e3ef04365903f79556c5ccccc2ce5db3e06eff23d337  progress.blood
235d140da7d4a39a69c5c088044c9e59aa83d483fe840085cea541deecc56cf7  disk.blood
```

## Immutable generation read accessor regression
Appended reopen_generation requiring independent sealed Source pool replay and exact candidate catalog rebind by that immutable pinned digest; generation_previous getter. Does not change active pointers, reconcile intent, write API, or original formats. Actual original VM2/2, native release3/3, check/lint0 and real SIGKILL/restart all passed again. Interrupted after candidate pointer advanced, exact old sync pointer and intent preserved; fresh process reconciled actual evidence, retired old route401 and acquired row6 via route402; second fresh process verified exact two-link partial checkpoint, routes403/404, nine evidence records, no admission. The node-checkpoint-catalog combined native/crash tests also exercised immutable old/new sync refs. Updated disk.blood SHA256: c712c5444a2d9e2c63ea4e1389739d50802a704c4dd08868089b60ef260b09da. Existing corpus and progress.blood unchanged.
