# GetConnections count-only successor (source only)

Versioned successor of `blood-port/configured-daa-idle-native-verified/overlay/dual/state.blood` at git blob `790658e817516188d73a700c1eced1238fdf44ec` on main `fd2f43cc3ec8827e26f20b76c7fa6a98ce031d88`.

The canonical overlay is not modified. No second roster is introduced. `successor/state.blood` is that owner plus method 1102.

- Request field 1102: omitted payload or exact field-1 false `[8, 0]` returns response field 1103.
- Exact field-1 true `[8, 1]` is `Unsupported`. Any other payload is `Malformed`.
- `clients` is omitted. `peers` is 1 only when `Roster.phase` is `Active`, otherwise the response body is empty.
- The pre-peer probe allowlist remains 1016 and 1094. Method 1102 is not added to it.
- Ordinary `rpc(a, r, wire)` still calls `rpc_phase(..., false)`. On that path only, field 1102 returns the count message. The probe path still refuses it.
- Canonical `overlay/dual/entry.blood` is unchanged and still calls the canonical `rpc_phase`. This successor is not staged into that listener.

Pinned id-4 wires, not executed here:

- absent request `[168, 6, 4, 242, 68, 0]`
- false request `[168, 6, 4, 242, 68, 2, 8, 0]`
- true request `[168, 6, 4, 242, 68, 2, 8, 1]`
- no active peer `[168, 6, 4, 250, 68, 0]`
- one active peer `[168, 6, 4, 250, 68, 2, 16, 1]`

No compiler, stage, generator, download, network, or runtime was used. Tests are source only and UNRUN.
