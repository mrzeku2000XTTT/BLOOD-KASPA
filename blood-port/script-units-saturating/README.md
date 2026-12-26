# ScriptUnits saturating arithmetic

Pinned Rusty Kaspa v2.3.0 `ScriptUnits` arm of `consensus/core/src/mass/units.rs`: `saturating_add`, `saturating_sub`, and `checked_sub`.

Values are `u64` script units. `saturating_add` clamps at `2^64-1`. `saturating_sub` clamps at 0. `checked_sub` returns none when the result would be negative, and the exact difference otherwise.

Known points: `1 + 2` is 3; `u64::MAX + 1` and `u64::MAX + u64::MAX` stay at `u64::MAX`; `5 - 3` is 2; `3 - 5` saturates to 0 and `checked_sub` is none; `5 - 5` is 0.

This package does not implement `ComputeBudget::checked_covering_script_units`, the compute-budget allowed-script-units path, or the `SigopCount` gram conversion. The panicking `Add` and `Sub` operators are not ported. The numbers are offline arithmetic. They are not script execution, not a mempool decision, not current virtual state, and not an adoption permit. `current_adoption_allowed` and `live_sync_enabled` stay false.
