# Mass unit scale

Pinned Rusty Kaspa v2.3.0 `consensus/core/src/mass/units.rs` at `2607c4629fe3eddad4e957247c6955358fc96e04`. This package ports only `ComputeBudget::to_grams` and `From<Gram> for ScriptUnits`.

One compute-budget unit is 100 grams. `to_grams` accepts a budget from 0 through 65535 and returns `budget * 100`. A budget above 65535 is rejected. One gram is 100 script units. `script_units_from_grams` accepts a gram count up to 184467440737095516, the largest count whose product fits in `u64`, and returns `grams * 100`. A larger gram count is rejected.

Known points: budget 0 is 0 grams; budget 1 is 100 grams and 10000 script units; budget 5 is 500 grams; budget 65535 is 6553500 grams; budget 65536 is none. 184467440737095516 grams is 18446744073709551600 script units. 184467440737095517 grams is none.

This package does not implement `ComputeBudget::checked_covering_script_units`, the free per-input allowance, or the `SigopCount` gram conversion. It does not implement `ScriptUnits` saturating arithmetic. The numbers are offline scale conversion. They are not script execution, not a mempool decision, not current virtual state, and not an adoption permit. `current_adoption_allowed` and `live_sync_enabled` stay false.
