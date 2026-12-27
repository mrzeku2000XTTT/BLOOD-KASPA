# Native consumer of receipt-gated historical wallet index queries

Adds one actual single-shot read-only command to the existing Blood wallet CLI:

    archive-watch-verify-query <before-prefix> <4996|5000> <after-prefix> <4996|5000> <receipt-file> <query-file> <devnet-address> [up to 13 watches]

Both input files must be regular, bounded, no-follow inputs. The receipt has the previous exact 262240-byte file bound; the canonical query output permits at most 32768 bytes plus one optional LF. The typed original response is at most 4096 bytes and at most 14 entries (this CLI invocation's argument bound permits 13 watches). All existing commands and the previous exact receipt/query producers are unchanged. A parsed response is not made into authoritative wallet state, even within the historical archive. Verification stdout is a scoped status, not an unqualified RPC success or subscription acknowledgement.

## Shared exact consumer and original wire contract

The existing private canonical parser rejects unknown fields, incompatible wire types, duplicate singular fields, malformed/nonminimal varints, impossible lengths and excessive field counts. The new decoder applies it to original pinned `protowire.GetBalancesByAddressesResponseMessage` (repeated field 1) and nested `RpcBalancesByAddressesEntry` (address string 1, balance uint64 2). The prior canonical response encoder is then reused to require exact raw byte equality. This checks valid canonical Devnet addresses, duplicate watch refusal, omitted zero defaults, full u64 values, current response not mixed with error fields, and exact original request order. No new parser or alternative receipt authority is introduced. Query scope, response type, digest, source scope, query order, historical-only flags, and explicitly absent authority/live/transport/notification activity are checked before rooted regeneration.

Then the exact already verified native query producer reopens the supplied canonical receipt against both independently sealed archive roots, and sums the indexed records from the same after-state. The raw query JSON must equal that newly generated output byte-for-byte. This protects against an attacker recomputing a valid canonical protobuf response with a false amount, against a different receipt even for the same watch, against inconsistent display fields/source metadata/hash, and against extra or duplicate JSON fields. Success reports exact receipt and payload digests, entry count, canonical typed roundtrip, source and receipt binding, and original query order. All current authority, live balance, actual RPC exchange, subscription, apply, ownership, and persistence flags remain false. Refusal uses the existing exit 2 and no stdout.

The original seven Rusty Kaspa v2.3.0 source files and source pins are identical to the previous query package. The pinned original protobuf is independently used to roundtrip each real accepted response and to build a forged but structurally valid adversarial response. Original source-derived semantic parity only; no actual Rust RPC call or current-wallet service occurs.

## Reproduction

- BLOOD: absolute verified Blood 0.0.22 executable with matching compiler toolchain/runtime. PROTOC: original protobuf compiler available on PATH or absolute.
- QUERY_STAGE: previous exact staged receipt-query native wallet owner workspace; stage-pins.json locks 181 original staged Blood files, excluding prior compile-only probe.
- RUST_CHECKOUT: exact original v2.3.0 commit `2607c4629fe3eddad4e957247c6955358fc96e04`, with all seven original-pins.json hashes checked.
- OLD_PREFIX, NEW_PREFIX, TN10_PREFIX: retained original 4996/5000 and unsynced local node fixtures (cold-source-sha256.txt).
- WALLET_MANIFEST: pinned original fixture-manifest.json SHA256 935566eaf4f34b56b3e017b1e16253bab4defc95c60a992843288141b236a625.
- QUERY_RECEIPT: previous exact native query verification.json SHA256 a61674f310f4049865165de83ae69b72ee20d940c7fba7c8c0862af385141583 (contains original 6816/6820 row query results and independent protobuf parity).

Run ./test.sh: stages only the existing owner Blood sources and small overlay, verifies original source and prior source pins, runs check/lint and both native/VM tests, builds the actual wallet CLI and verifies against existing cold source. Every original cold file is hashed before/after every invocation. No new full-node build, corpus copy, store write, current RPC/notification subscription, network, real wallet, keys, signing, broadcast or funds.
