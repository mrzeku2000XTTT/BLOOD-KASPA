# Runner41 delta (not a patch and not a launcher)

Do not apply this file to `runner41/run_once.py`. That file stays immutable. This package has no `run_once.py`, no shell launcher, and no permission to execute.

## Why the old runner cannot accept the joint stage

- `PURE` / `NATIVE` remain `70d8808e…` / `712f562f…`, and both length asserts require 475 and 476.
- `pure_stage_bytes` / `native_stage_bytes` remain 9181348 / 9183185. The joint budgets are 9199464 / 9201301.
- The VM marker is `picked=8` and the native marker is `picked=9`.
- Native setup appends `dual/timing_native_tests.blood` onto the pure map. The 479-file ledger already contains that same file, SHA `8618f41a…`. Appending it again would be a second copy.
- `changes=={'dual/entry.blood','dual/state.blood','dual/state_tests.blood'}` is the old composed38 delta. The joint delta from composed41 is only `dual/state.blood` and `rpc-lab/protocol.blood`, plus three added test files. `dual/entry.blood` stays `f2186b9c…`.

## Successor asserts, still unrun

A later qualified runner, not this package, would pin the 478/479 ledgers and the two byte budgets. It keeps `blood test dual` at `picked=13` on the VM stage and `picked=14` on the native stage, and it keeps every old check and lint path for `rpc-lab`, `dual`, and `native-node`, plus the native-only dual check and lint. It also runs separate `rpc-lab` VM and native lanes. Each must record `picked=2 executed=2 passed=2 failed=0 skipped=0 refused=0` and an explicit `cache=0`, for the two named groups only. Those two groups are not inside the dual 13/14 counts. No input pin is treated as present unless its exact runner path was hashed.

The same binary would still run the previous 35 services (7 legacy, 2 timing, 8 missing-method status 3, 18 DAA) and 12 preflight refusals. New work is 36 services: per protocol, 17 terminal services plus one active/post encounter, on both v10 and v11. The active stream is 15 frames then one status 0, with the roster frame checked by existing `dual.inspect_peer`. The post-peer stream is 12 frames then one status 0. A terminal stream is either two reply frames then one status 12, or zero frames then one status. No per-message trailers. Cap 16, two slots, no third slot, no fake profile, and no UTXO index.

Until the missing-input matrix in `CONTRACT.json` is present on an authorized route, those asserts must not be launched.

PYEXE stays `Path(sys.executable).resolve()` with its old pin. The retired `configured-rpc-check-dec27-0725/ws` tree is compared with the BASE ledger and is not retrieved or executed.
