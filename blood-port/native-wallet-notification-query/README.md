# Receipt-gated native archived UTXO-index query

Adds one actual command to the existing native watch-only wallet CLI:

    archive-watch-query-export <before-prefix> <4996|5000> <after-prefix> <4996|5000> <receipt-file> <devnet-address> [up to 14 watches]

It shares the existing private verified receipt consumer rather than writing a competing verifier or store. The original verify-only command remains byte-for-byte compatible on its stdout. Both commands reopen the two exact sealed archive snapshots and compare the canonical supplied receipt to the independently generated exact original export. This query does not apply notifications. It calculates a read-only historical projection from the same in-memory verified *after* state, not from a trusted field inside the supplied receipt, so a structurally valid receipt is insufficient to authorize even this local historical query.

## Original behavioral contract

Rusty Kaspa v2.3.0 `2607c4629fe3eddad4e957247c6955358fc96e04`:

- `indexes/utxoindex/src/stores/script_public_keys.rs::get_balance_from_script_public_keys` sums **every** indexed entry amount per script, including a zero sum for an empty script bucket. The store manager and index delegate this operation.
- `rpc/service/src/service.rs::get_balances_by_addresses_call` requires the UTXO index and refuses transitional IBD state. It then projects the resulting script sums in the caller's original address order; this is distinct from the canonical receipt order.
- `rpc/grpc/core/src/convert/address.rs` encodes each entry's address and balance (with the default zero) and no error. `convert/message.rs` emits the successful repeated entries and no outer error.
- Original `rpc.proto` defines `GetBalancesByAddressesResponseMessage` (repeated field 1) and `RpcBalancesByAddressesEntry` (address string field 1, amount uint64 field 2, optional error field 1000).

All seven file hashes are pinned and verified at staging. No current RPC exchange occurs; the command returns a scoped JSON wrapper, exact original protobuf-shaped payload hex and SHA256, and explicit `VerifiedHistoricalProjection` status. The response bytes omit protobuf default zero amounts, preserve input query order and omit error fields only on successful historical verification. All refusals retain the original native CLI failure behavior: exit 2 and no response payload on stdout. It does not claim actual current node readiness or subscription registration. It deliberately uses a local historical wrapper rather than putting an unqualified current RPC success on an RPC socket.

The implementation directly sums matching rooted rows with checked u64 addition. Per-watch totals must independently agree with the existing maturity-bucket partition (mature + pending + diagnostic stasis), but the response is an **indexed unspent total** and not a spendable wallet balance. It uses the existing canonical address checks, explicit 14-address bound, checked row collection, overflow and duplicate rejection. It also bounds the response payload to 4096 bytes.

## Evidence and reproduction

The Python oracle reads the exact previous original archive reconstruction receipt rather than taking amounts from the implementation's response. All original rows for 4996 and 5000 (6,816 and 6,820 records) are matched by the pinned watched script and directly summed independently. Native query response bytes are independently encoded by the original pinned schema using protoc, and each output undergoes a full decode/encode roundtrip. The valid zero watch is included. Positive cases cover forward and reverse receipts, reversed request order versus identical canonical receipt, same-root and absent-address queries. Negative cases include rehashed canonical forged protobuf amount, wrong roots, wrong watch roster, malformed or live scope, symlink, oversize and missing receipt, unsynced/current command refusal and unsupported notification registration or signing/broadcast. Every existing cold input file is hashed before and after every native process. No connected node, real wallet, funds, private key, signed transaction, live notification, network connection, or database writes.

Required existing local paths:

- BLOOD: absolute Blood 0.0.22 compiler and matching native toolchain/runtime, PROTOC: absolute installed matching protobuf compiler or available on PATH.
- VERIFIER_STAGE: previous exact staged native wallet receipt verifier source-only workspace, exclude compile-only probe; stage-pins.json locks 179 prior owner source files. This overlay does not copy any full corpus, store or compiler cache.
- RUST_CHECKOUT: pinned original v2.3.0, exact commit above; original-pins.json specifies all seven source hashes.
- OLD_PREFIX, NEW_PREFIX, TN10_PREFIX: retained genuine original archive 4996/5000 and unsynced local node fixture prefixes. cold-source-sha256.txt lists exact unchanged files.
- WALLET_MANIFEST: original fixture-manifest.json SHA256 935566eaf4f34b56b3e017b1e16253bab4defc95c60a992843288141b236a625.
- SOURCE_RECEIPT: independently reconstructed original archive source-receipt.json SHA256 67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53.
- VERIFIER_RECEIPT: previous verifier verification.json SHA256 8465f0ba61e1f8b83f7032d6e2934a1090efd24841487a47423bd61447e7c89c.

Run ./test.sh to stage exact prior source, verify all pins, run compiler check/lint, VM/native unit tests, compile only the actual native wallet CLI, test original-row sums and original-protobuf byte parity against existing cold roots, and refuse external compile-time access to the new private verifier/query helpers. No new full node build. Scope is original-source-derived historical result semantics and original-schema protobuf parity, not execution against a live Rust node or a full Rust wallet SDK.
