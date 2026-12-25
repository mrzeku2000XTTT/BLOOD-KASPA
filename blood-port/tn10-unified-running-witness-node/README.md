# One native running lifecycle: witness intake then read-only service

This is the next actual integrated node milestone, not another standalone
fixture. Prior verified `tn10-unified-witness-intake` source remains
unchanged. The new native front opens **one actual Running lifecycle**,
receives five original public captured local producer witnesses over one
actual h2c P2P stream, validates and atomically commits each candidate
event, then updates the existing dirty lifecycle marker to the newly
committed evidence generation under the **same epoch**. After the exact
independent source expansion, the same Running handle and same process
bind actual read-only local genesis P2P and RPC listeners; only after
that local serving closes does the lifecycle close once.

The startup companion `refresh_running` consumes an already opaque
Running, validates exact original marker bytes, configured genesis and
actual newly committed source-replayed persistent generation. It
requires the existing transition/ancestor checks and refuses unchanged
state; no alternate journal, state authority, invisible lifecycle
restart or current accepted-state writer. The new ActiveWitness is
opaque; actual existing multi-route plan and commit used. Failures
preserve already verified candidate receipts and dirty lifecycle when
uncertain; no quiet recovery. One writer only.

## Explicit command
Use prior dynamic source19 `init`, `batch-seed`, `batch-body`, exact
producer fixture and request-only `KBNWIT01` plan. Then:

```
blood-running-node --offline-acquire PREFIX ROSTER ROSTER_SHA \
  run-witness-service REFERENCE_PIN LOCAL_PRODUCER_PORT \
  REQUEST_PLAN PLAN_SHA EXPANDED_SOURCE_PIN NEXT_ROUTE \
  --isolated-loopback-witness
```

Local producer is the exact prior separately linked read-only native
24-witness service, hardcoded loopback. The consumer does not read or
link producer reply files; each received original raw reply SHA and
actual current selected route validated, followed by actual unchanged
running marker/phase check and exact native apply. Existing local
read-only P2P/RPC then starts **sequentially after acquisition**, not
concurrently; no public peers, no live historical route permission,
no current history import or accepted-state writes.

`./test.sh` stages exact prior source with the new companion, checks/lints,
tests VM request-plan and native no-op refresh, external privacy probe,
native linked executable, and actual local producer, same-PID service and
interrupted acquisition recovery in a fresh loopback-only net/PID
namespace. Supply `PRODUCER_BIN` pointing to the exact prior verified
producer to avoid rebuilding duplicate producer; otherwise runner builds
it from verified source. The independent official proto compiler and
Blood 0.0.22 native toolchain required.

All current authority gates remain false. Local known status is only the
configured authenticated genesis. The acquired current body evidence is
not accepted-past state or live IBD.
