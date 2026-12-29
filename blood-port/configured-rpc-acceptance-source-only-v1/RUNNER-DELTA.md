# Runner41 delta (not a patch and not a launcher)

Do not apply this file to `runner41/run_once.py`. That file stays immutable. This package has no `run_once.py`, no shell launcher, and no permission to execute.

## Why the old runner cannot accept the joint stage

- `PURE` / `NATIVE` remain `70d8808e…` / `712f562f…`, and both length asserts require 475 and 476.
- `pure_stage_bytes` / `native_stage_bytes` remain 9181348 / 9183185. The joint budgets are 9199464 / 9201301.
- The VM marker is `picked=8` and the native marker is `picked=9`.
- Native setup appends `dual/timing_native_tests.blood` onto the pure map. The 479-file ledger already contains that same file, SHA `8618f41a…`. Appending it again would be a second copy.
- `changes=={'dual/entry.blood','dual/state.blood','dual/state_tests.blood'}` is the old composed38 delta. The joint delta from composed41 is only `dual/state.blood` and `rpc-lab/protocol.blood`, plus three added test files. `dual/entry.blood` stays `f2186b9c…`.

## Successor asserts, still unrun

A later qualified runner, not this package, would pin the 478/479 ledgers and the two byte budgets, then expect `picked=13` and `picked=14` from `blood test dual`. It would not add a `rpc-lab` compiler lane: those two groups are selected by `rpc-lab/*_tests.blood` and stay outside the dual count.

The same binary would still run the previous 35 services (7 legacy, 2 timing, 8 missing-method status 3, 18 DAA) and 12 preflight refusals. New work is 36 services: per protocol, 17 terminal services plus one active/post encounter, on both v10 and v11. The active stream is 15 frames then one status 0, with the roster frame checked by existing `dual.inspect_peer`. The post-peer stream is 12 frames then one status 0. A terminal stream is either two reply frames then one status 12, or zero frames then one status. No per-message trailers. Cap 16, two slots, no third slot, no fake profile, and no UTXO index.

Until the missing-input matrix in `CONTRACT.json` is present on an authorized route, those asserts must not be launched.
