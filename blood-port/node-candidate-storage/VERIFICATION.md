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
