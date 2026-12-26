# Sigop-count grams

Pinned Rusty Kaspa v2.3.0 `SigopCount` arm of `consensus/core/src/mass/units.rs`, plus the sigop path of `ComputeCommit::allowed_script_units`.

`SigopCount` is a `u8`. One count is 1000 grams and 100000 script units (`1000 * 100`). Allowed script units add the shared 9999 free units per input: `count * 100000 + 9999`. A count above 255 is rejected.

Known points: count 0 is 0 grams, 0 script units, and 9999 allowed; count 1 is 1000 grams, 100000 script units, and 109999 allowed; count 255 is 255000 grams, 25500000 script units, and 25509999 allowed; count 256 is absent.

This package does not implement `ComputeBudget::checked_covering_script_units` or the compute-budget `allowed_script_units` path. The numbers are an offline mass-unit conversion. They are not script execution, not a mempool decision, not current virtual state, and not an adoption permit. `current_adoption_allowed` and `live_sync_enabled` stay false.
