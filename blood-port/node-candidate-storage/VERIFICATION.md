# Final native and VM verification

Pinned actual Blood 0.0.22 + native clang19. Final check succeeded;
package lint 0 findings; VM 3/3 and native release 5/5, no final
refusals. The initial VM grouped too many repeated real PoW checks
in one case and reached its byte cap; split independent bounded
cases then all three passed. The optional direct executable initially
could not use a test-local helper; production crash-only entry
reconstructs the same real sources itself. Final actual executable
build and process kill/restart passed.

Final native release cases:
- actual indexed archive checkpoint stays read-only across current
  candidate storage: PASS
- actual ten current TN10 bodies and routed evidence durable monotone
  catalog with zero admission: PASS
- actual current header proof candidate codec never admits: PASS
- actual isolated body candidate remains blocked: PASS
- candidate digest manifest bounds and relay receipt requires sealed
  route: PASS

Actual controlled private subprocess:
```
ok: built kaspa.node_candidates.main
SIGKILL after one of two new candidate writes: old header-only manifest unchanged
Fresh process reconstructed actual pipeline and routed session, activated three evidence objects
Second fresh process rebound all exact sources and confirmed zero current admissions/state writes
```

The test runner killed only its own private process after a stable
first new candidate write and before activation. A fresh process
reconstructed the original independently verified pipeline and relay
session, rebound the prior immutable state, published the exact
expected pointer, and another fresh process again rebound all source
evidence. The original indexed archive integration also confirmed
the 6,814-row checkpoint's unchanged active digest. This is proof
at an explicit interrupted staging boundary, not arbitrary hardware
power-loss certification. No active current TN10 UTXO writes,
accepted current status, live peers, keys, or funds.

## Explicit cross-package authority privacy audit

All non-public production helpers were changed to explicit `priv fn` (public API and exact fixture bytes unchanged), since Blood 0.0.22 bare functions are externally reachable. Typecheck/lint0 and all positive regressions were rerun. VM3/3, native5/5, real SIGKILL/restart passed; node_candidates.decode and rebind refused unbound_name in tn10-sync-progress-store privacy probe.

Post-fix production source SHA-256:

```
bd2bccf81a7c36ee5426241e0fab8b9f3d809973c8cc21480a46e8ba1fb41a46  evidence.blood
b5a9167854becba8bf7eae6777d670a15d51d6576dd27b35dbf1e7b5154a8cea  catalog.blood
d715a20593bece39365516fa36dee9fc98807732c600858408e49b42114bb974  disk.blood
```

## Immutable generation read accessor regression
Appended reopen_generation requiring exact sealed original candidate roster and archive reference, plus generation_previous getter. Neither changes write methods, object formats, or gates. Actual original VM3/3, native release5/5, check/lint0 and real SIGKILL/restart all passed again. Interrupted after one of two candidate writes; fresh process reconstructed actual pipeline/route evidence, and another fresh process confirmed exact three evidence records with zero admissions/state writes. The node-checkpoint-catalog combined native and crash tests also exercised immutable old/new page catalog references. Updated disk.blood SHA256: 2f8aa3ae6189c1b7617bc76c7d4dc16452b4a23d9d6f1a9e14855d6ce9af289f. Existing corpus and other production files unchanged.
