# Transaction estimated serialized size

Pinned Rusty Kaspa v2.3.0 `consensus/core/src/mass/mod.rs` at `2607c4629fe3eddad4e957247c6955358fc96e04`. This package ports `transaction_estimated_serialized_size`, `transaction_input_estimated_serialized_size`, `outpoint_estimated_serialized_size`, and `transaction_output_estimated_serialized_size`.

`HASH_SIZE` is 32. `SUBNETWORK_ID_SIZE` is 20. The estimate is a deterministic sum of fixed fields and supplied lengths. It is not a serializer. Empty version 0 with payload length 0 is 94. One zero-script output and no covenant is 112. One zero-length signature script at version 1 is 148.

Each input contributes 32 + 4 + 8 + signature-script length + 8, plus 2 when the version is at least 1. Each output contributes 8 + 2 + 8 + script length, plus 34 when a covenant is present. The fixed tail is lock time, the 20-byte subnetwork id, gas, the 32-byte payload hash, and the payload length field, then the payload length itself.

This package does not implement storage mass, UTXO plurality, compute-budget covering script units, sigop grams, or ScriptUnits saturating arithmetic. The number is not a mempool admission decision, not current virtual state, and not an adoption permit. `current_adoption_allowed` and `live_sync_enabled` stay false.
