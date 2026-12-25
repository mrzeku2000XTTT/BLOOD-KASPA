# Consensus UTXO storage key codec (Blood 0.0.22)

Offline byte compatibility for the *logical key* used by Rusty Kaspa's consensus UTXO set. This is not an on-disk storage backend. It takes no capabilities, opens no database, and uses no wallet keys, network or funds. Transaction IDs are already-computed raw bytes.

- `encode_key(tx_id, index)`: requires exactly 32 transaction ID bytes; appends a little-endian u32 output index, retaining only bytes through its highest nonzero byte, with **one** zero byte for zero. Returns 33–36 bytes.
- `decode_key(key)`: accepts exactly 33–36 bytes and restores the index with high zero padding. Like Rust it accepts **nonminimal representations**: an index of 7 may be stored as `07`, `07 00`, `07 00 00`, or `07 00 00 00`. Encoding the decoded number produces only `07`.
- These keys sort lexicographically by bytes, **not** numerically by index. They do not include a store prefix, wire-format outpoint, script-public-key bucket or covenant identifier. Never try to infer/strip a store prefix by length; upstream supplies the prefix independently.

## Pinned sources

Source references in this archive, corresponding to the project's Rusty Kaspa v2.3.0 baseline (tag commit `2607c4629fe3eddad4e957247c6955358fc96e04`):

- `consensus/src/model/stores/utxo_set.rs`: `UtxoKey::{AsRef,TryFrom}` and `From` implementations between `TransactionOutpoint` and `UtxoKey`; upstream `test_utxo_key_conversion`. Archived file SHA-256: `28c859a95045f1d87654ee8daa819295a045f3e080524899575256b6eac0b80f`.
- `crypto/hashes/src/lib.rs`: `HASH_SIZE = 32`; `Hash::as_bytes` and `Hash::from_slice`.
- `consensus/core/src/tx.rs`: `TransactionIndexType = u32`.
- `database/src/key.rs::DbKey::new`: the database prepends the store prefix separately. Do not mistake UTXO value serialization or UTXO index stores for this key layout.

## Repeat checks

From this directory (Blood 0.0.22 and, for the last check, Python 3):

    blood test --engine vm
    blood check
    blood lint
    python3 verify_vectors.py /absolute/path/to/blood

Observed: 9/9 checked-in VM tests, package check OK, zero lint findings. The generated-vector check additionally passed 106/106 Blood VM tests: 106 distinct canonical encodings, their decodings and 156 extra accepted padded decodings, with different 32-byte IDs. Independent expected bytes come from the pinned format implemented via Python integer byte conversion (deterministic seed). **Not** a cross-process Rust run, node interoperability test, live DB read, or proof that any other storage key/value is compatible. Next gate: exercise the same fixtures against the actual Rust crate and add UTXO value serialization separately.
