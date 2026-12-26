# Personal-message signing hash

Pinned Rusty Kaspa v2.3.0 `PersonalMessageSigningHash` in `crypto/hashes/src/hashers.rs` at `2607c4629fe3eddad4e957247c6955358fc96e04`, and `calc_personal_message_hash` in `wallet/core/src/message.rs`.

The function is BLAKE2b-256 keyed by the 26 ASCII bytes `PersonalMessageSigningHash`. The input is the raw message bytes. `calc_personal_message_hash` writes those bytes once and finalizes. Empty input, a single `0x01`, `Hello Kaspa!`, the published kanji and long personal-message texts, and the hashers.rs sample payloads are known answers. The empty digest is not the `TransactionSigningHash` empty digest.

This is not message signing or verification, not a private key, and not Schnorr. Incremental hasher reset and the other hash domains are not this package. `current_adoption_allowed` and `live_sync_enabled` stay false.
