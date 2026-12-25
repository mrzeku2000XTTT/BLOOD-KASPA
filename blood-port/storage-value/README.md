# Standalone consensus UTXO value codec — Blood 0.0.22

Experimental, offline, public-data implementation of the well-formed bincode 1.3.3 `UtxoEntry` value layouts used by Kaspa's consensus UTXO-set store. No database, secrets, signing, cryptographic key generation, network or funds. This is not an implementation of UTXO values embedded in outer structs/collections, distinct index UTXO records, Borsh, RPC JSON, transaction validation or the RocksDB storage backend.

## Binary contract

Order from Rust's `UtxoEntry` and its ScriptPublicKey/Hash serializers:

| Field | Width |
|---|---|
| amount | LE u64 |
| script version | LE u16 |
| script byte count | LE u64 |
| script bytes | exactly declared count |
| block DAA score | LE u64 |
| coinbase boolean | 1 byte: 0 or 1 |
| covenant ID | current: one-byte tag 0 for None, or one-byte tag 1 plus raw 32-byte hash for Some; legacy: no tail |

`encode_entry(entry, legacy)` returns bytes of either exact well-formed representation; legacy with a present covenant is rejected, and present covenant bytes must be exactly 32 bytes. Current is the representation emitted by Rust's current UtxoEntry Serialize; legacy is an explicit compatibility/export mode only.

`decode_entry(bytes, allow_legacy)` returns a decoded entry and a flag indicating legacy. The caller must choose the compatibility policy. For known current records use `allow_legacy=false`. In compatibility mode an exact four-field record with no tail is recognized as legacy; without schema context this cannot be distinguished from a current record truncated just before its tag. No partial Some hash, unknown Option tag, extra bytes, invalid boolean or invalid script length is accepted. This is a **deliberately stricter boundary** than the upstream Rust custom visitor, which converts every error reading the last optional field to None, not exclusively EOF. The Blood decoder does not reproduce permissive bincode trailing-data behavior. Strict malformed-data handling is not a claim of exact Rust error-path equivalence.

Lab script bound = 65,536 bytes; maximum whole standalone record = 65,596 bytes; minimum = 27 (legacy empty script). Bounds are checked before allocating script/hash output. The script bound is a lab resource policy, not Kaspa's script consensus limit. All representable u16 versions, 64-bit unsigned scores/amounts and byte patterns are serialized without asserting economic validity, script validity, covenant membership, owner, or that the output exists. Those validations are separate.

## Sources and provenance

Source inspected in the supplied Rusty Kaspa v2.3.0 baseline archive (tag commit 2607c4629fe3eddad4e957247c6955358fc96e04):
- `consensus/core/src/utxo/utxo_entry.rs`: field order, custom non-human-readable deserializer, frozen PRE_TOCCATA_HEX, POST_TOCCATA_NONE_HEX and POST_TOCCATA_SOME_HEX, encoder/decoder fixture tests. Archive SHA-256 `beb798ab249fc407920869f77fccc6d0c9afaf871fe0d6ab0f715db1171e4263`.
- `consensus/core/src/utxo/pre_toccata.rs`: old four-field shadow record used in upstream fixture tests.
- `consensus/core/src/tx/script_public_key.rs`: ScriptPublicKeyInternal serializes version followed by byte slice on non-human-readable path; version u16. Archive SHA-256 `4c535653d5af61eba0ebe84311e2e5b651db245fcecb9503bd215f9e22775b6f`.
- `crypto/hashes/src/lib.rs` and `utils/src/serde_bytes_fixed_ref/ser.rs`: non-human-readable Hash serializer uses a fixed 32-byte tuple without a length prefix.
- `consensus/src/model/stores/utxo_set.rs::DbUtxoSetStore` stores Arc<UtxoEntry>; `database/src/access.rs::CachedDbAccess` serializes values with bincode; serde's Arc wrapper delegates to the entry. The codec is grounded in the frozen UtxoEntry fixture bytes, not extracted database records.
- `Cargo.toml`: bincode requirement 1.3.3.

## Repeat tests

From this folder using Blood 0.0.22 (native tests additionally require a supported Clang and working Linux native toolchain):

    blood test --engine vm
    blood test --engine native
    blood check
    blood lint
    python3 verify_vectors.py /absolute/path/to/blood vm
    python3 verify_vectors.py /absolute/path/to/blood native

Observed: 9/9 checked-in VM tests and 9/9 native tests; check succeeded, lint had zero findings. Three tests directly use pinned upstream literal fixture constants, including migration of legacy None into the current encoding. Other tests cover strict rejection of all truncated current Some records, invalid tags/boolean/length, trailing bytes, unsupported covenant width, full u64 range, empty script and maximum bounded script. Separately, 48 independent deterministic Python standard-library struct.pack expected-byte vectors passed in each engine (16 each pre-Toccata, current None, current Some). Inputs are synthetic public byte arrays. The independent vector check constructs bytes outside Blood, but is not an executed Rust bincode oracle.

Next gate: execute actual Rust crate fixture generation/deserialization in an isolated synthetic public-data process, compare valid-value bytes and document the strict reader policy differences, then implement the remaining concrete storage value types, atomicity tests and storage backends separately.
