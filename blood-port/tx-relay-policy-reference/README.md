# Original transaction relay throttle/fanout/scan timing (pure Blood)

A tiny standalone policy module, independent of archived and current node
state. No sockets, RNG, Hub, peer I/O, actual transaction requests, admission,
broadcast, signature work, mining, wallet or current state. Exposes only
bounded simulated request positions, peer-selection plans and scheduling
diagnostics, never a send/admission capability.

## Exact pinned original policy

* `mining/src/lib.rs::P2pTxCountSample::sub` subtracts elapsed duration and
  cumulative count with saturation. `protocol/flows/src/v10/txrelay/flow.rs`
  samples only when `now > last_checked_time + 10000` (strict), then
  `check_tx_throttling` computes forward sample delta. Positive count deltas
  enter strictly above 3000 TPS and leave strictly below 1500 TPS. Zero count
  delta does not change throttle, although the snapshot advances. Saturating
  count multiplication and zero-duration division fallback are retained.
* **Exact source direction, not a silent correction:** current
  `request_transactions` in this pinned v2.3.0 source computes
  `curr_snapshot - latest`, not latest-minus-previous. With monotone
  cumulative samples its computed request-rate delta is normally zero, so
  throttled requests retain a numeric limit 3000 even if the sampling
  hysteresis has entered throttle. This port preserves the original
  arithmetic (including saturating regression cases), and distinguishes it
  from forward sampling. For zero numeric request limit, the original loop
  attempts the first available position and checks the limit **after** that
  insertion attempt; it may therefore request one item or none. No
  production behavior change is claimed or applied.
* `protocol/p2p/src/core/hub.rs::select_some_peers` tries half outbound,
  fills inbound shortage using more outbound, and fills remainder inbound.
  `protocol/flows/src/flowcontext/transactions.rs::broadcast` requests 8
  peers when throttled, all supplied connected hub peers otherwise.
  This module reproduces exact quota counts and consumes an independently
  supplied **permutation of simulated peer identities** for an eligible
  ordered subset; it does not implement or claim the actual randomized
  `rand::IteratorRandom::choose_multiple` identity distribution, HashMap
  ordering or actual broadcast. Unthrottled plans retain the supplied
  hub-value order. Duplicate or malformed sampled peer rosters refuse.
* `TransactionsSpread::should_run_mempool_scanning_task`: 10s start gate
  at equality, running guard, whole-second delta rounded up to the next
  multiple of 10, alignment added to previous anchor (potentially ahead
  of current instant). Every third job condition `is_multiple_of(3)` is
  reproduced as modulo; job zero also yields the true modulo predicate,
  but no action is authorized. A completion without a running task is
  rejected rather than invoking Rust's assert panic.

Fixture timestamp units are explicit u64 nanoseconds and wall ms; actual
Rust Duration supports a larger domain. Lab sample requests capped at 4096
simulated reservation outcomes and peers at 128 unique simulated keys,
covering 3000 request threshold and fanout 8, not upstream full inv capacity.
Exact arithmetic applies within bounds; timestamp overflow is refused.
Production near-sync gate, reservation scheduler (already verified in a
separate earlier package), actual fanout, inventory transfer and any
mempool validation remain separate. An availability Boolean here means a
simulated outcome of an attempted unknown-ID reservation, not proof of
current availability or network admission.

## Native reference and tests

`generate.py` validates four pinned original Rust source hashes and
extracts the actual Rust `P2pTxCountSample` type/Sub impl, throttle state
and check function, exact request arithmetic, Hub quota expression, and
scan alignment operations. Rust compilation substitutes only independent
counter/latest sample/clock/Boolean availability inputs for surrounding
network/mining-manager calls, and suppresses warning side effects; the
reservation loop models the same insertion-success and post-attempt break.
The scanner uses synthetic Duration inputs, equivalent modulo predicate.
The compiled independent reference does **not** run Rusty Kaspa or any
peer/RNG/transport. A deterministic external permutation is supplied to
both implementations for quota-selection matching only.

Actual native Rust 1.85.1 produced 455 independent reference vectors:
84 sampling/hysteresis states, 22 request budget/order cases, 338 fanout
quota/supplied-order cases and 11 scanning states. `REFERENCE.json` pins
the extracted native Rust input, output and generated Blood fixture SHA-256.
The fixture also independently verifies every selected Rust request
position against the reservation pattern before emitting compact vector
data. Blood compares every selected position/order and all peer identities
for the supplied simulated order in VM and native release.
5/5 VM + 5/5 native declarations pass; five external compile-only probes
reject opaque policy state reads/writes and report-to-state conversion.
Lint zero. No previous state/network/archival execution or actual
public-peer/broadcast test performed.

## Reproduce

Linux with pinned Blood 0.0.22 and verified compatible native LLVM19, plus
verified native Rust 1.85.1 and its corresponding sysroot used **only** to
compile the tiny independent original arithmetic reference. No network or
previous stored peer/archive evidence is needed; source hashes above pin the
original Rust 2.3.0 input. The actual module is Blood-native; no Rust
runtime/engine is included.

```sh
BLOOD=/verified/blood RUSTC=/verified/rustc RUST_SYSROOT=/verified/rust-sysroot ./test.sh /new/private/scratch
```

The independent reference and stage are regenerated and strictly checked
against source and output manifests. Native executable/fixture source is
generated in private scratch, not shipped as an opaque binary.
