# Source-derived Borsh 1.8.1 adapter

This crate copies only the Borsh field order of the pinned Rusty Kaspa types. It does not compile the original workspace `Transaction` type. `cargo run` writes `receipt.json` for the five vectors pinned in `../reference.blood`.

Pin `2607c4629fe3eddad4e957247c6955358fc96e04`.

| Adapter field | Original span |
| --- | --- |
| `Hash` | `crypto/hashes/src/lib.rs` `Hash` line 46, `HASH_SIZE` line 32 |
| `SubnetworkId` | `consensus/core/src/subnets.rs` line 29, size line 12 |
| `SigopCount` | `consensus/core/src/mass/units.rs` line 30 |
| `ComputeBudget` | `consensus/core/src/mass/units.rs` line 69 |
| `ComputeCommit` | `consensus/core/src/tx.rs` line 75, `SigopCount` then `ComputeBudget` |
| `TransactionOutpoint` | `consensus/core/src/tx.rs` line 52 |
| `TransactionInput` | `consensus/core/src/tx.rs` line 133 |
| `ScriptPublicKey` | `consensus/core/src/tx/script_public_key.rs` line 63; Borsh writes version then script bytes at lines 345-349. Version type line 34 |
| `CovenantBinding` | `consensus/core/src/tx.rs` line 197 |
| `TransactionOutput` | `consensus/core/src/tx.rs` line 178 |
| `storage_mass` | `consensus/core/src/tx.rs` `TransactionMass` line 278, Borsh u64 at lines 301-305 |
| `Transaction` | `consensus/core/src/tx.rs` line 309 |

The original `ScriptPublicKey.script` is a `SmallVec`. This adapter stores those bytes in a `Vec<u8>`, which is the same Borsh sequence the manual serialize writes. The original `TransactionMass` is interior-mutable and serializes as a `u64`. This adapter stores that `u64` directly.
