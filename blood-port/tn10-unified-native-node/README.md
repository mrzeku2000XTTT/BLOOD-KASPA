# Unified native node entry: acquisition + local P2P and RPC

One actual Blood-native executable composes the prior reviewed runtime
acquisition core, multi-route dependency driver, native lifecycle and
checkpoint query, and same-process local genesis P2P/RPC service. The
normal acquisition mode still has no network capability. Only explicit
loopback service commands open local listeners, authenticated against
the exact same durable configured TN10 genesis checkpoint and current
candidate evidence generation. No public peers, active current UTXO
writer, current-history authorization or transaction signing.

The existing `--offline-node`, original strict `--offline-acquire`,
fixed-source `--loopback-node`, and local `client` commands remain. For
a larger actual independently pinned reference roster, the new commands
use the same `KBNACQ01` file and outer SHA specified in
`tn10-native-acquisition-node/README.md`, plus an explicitly selected
independent lookahead source pin from that verified roster. The lookahead
does not make future headers visible; actual strict routed responses and
independent exact canonical expansion still required.

```
blood-tn10-unified --offline-acquire PREFIX ROSTER ROSTER_SHA init
... batch-seed LOOKAHEAD SOURCE_PIN TARGET_ID BATCH_SIZE ROUTE
... batch-body LOOKAHEAD TARGET_ID BODY_FILE BODY_SHA
... batch-receive LOOKAHEAD RAW_ENVELOPE_FILE SHA
... batch-expand LOOKAHEAD EXPANDED_SOURCE_PIN NEXT_ROUTE
... batch-retire LOOKAHEAD NEXT_ROUTE
... batch-status LOOKAHEAD
... serve 10|11
... serve-recover 10|11 --prior-process-stopped
... recover --prior-process-stopped
```

Each invocation uses the exact runtime roster on the same private prefix.
Multi-route staging selects a real outstanding captured target dependency,
never skips previous awaiting item on same route, validates exact canonical
header/body and existing route metadata, keeps unknown external dependencies
unresolved, and can commit only the precisely staged revealed header set.
The actual multi-target closure, every target report, reference pin, phase
digest and all prior durable catalogue/generation/checkpoint pins are checked.
Wrong input/action preflight occurs before starting a durable mutation.
Existing true crash/restart lifecycle still applies, one writer only.
The original commit tail is moved verbatim into a private shared helper in
the combined stage, not a second persistence path. Exact previously reviewed
sources are staged unchanged except deterministic provider removal,
capability-safe native query core separation (no network access in acquire
package), and this commit-tail extraction. The previous packages and
their original standalone binaries/verification receipts are untouched.

## Reproduction
`./test.sh` requires pinned Blood 0.0.22, prior staged official native
toolchain, protoc, and fresh isolated loopback-only namespace capability
for the local test. It uses the existing source-only materializers, exact
original capture fixtures and the independently generated storage extension
oracles. No unknown installers, external endpoints or public peers. It
runs actual native process commands and compares the original 16 durable
generations and independent nonlinear closure/phase oracle. The local
service test opens that exact dynamically acquired generation, does actual
local P2P/Pong and independent RPC reads, then checks state unchanged,
including real process kill and explicit recovery.

## Scope
This is a long-running experimental port, not a current synchronized node.
The current testnet capture lacks authenticated ancestry to the configured
genesis, authenticated current pruning history and accepted-past UTXOs;
original archived historical proof cannot be reused as current authority.
The bounded runtime roster supports up to 16 source sets, each up to32
actual visible headers and existing 64 event/candidate store limit.
Historical response routes never become live transport permission.
