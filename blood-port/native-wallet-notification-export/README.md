# Native historical watch notification export

Adds archive-watch-export to the existing native Blood read-only wallet CLI owner. It uses the same authenticated archive reader and checked_events per-address/global balance projection as archive-watch-events and archive-watch-reconcile. It does not take caller-supplied event rows or emit a live transport frame.

    archive-watch-export <before-prefix> <4996|5000> <after-prefix> <4996|5000> <devnet-address> [more addresses]

The caller must already have the exact original persisted historical roots. The command cold-reopens and verifies each archived active manifest, referenced objects, original block/root/count, and canonical watched scripts. It computes the checked finite delta internally, bounded to 128 affected outpoints and a 65,536-byte notification payload. No alternative store or authority mechanism is introduced.

## Typed export contract

The result is a custom historical JSON receipt, not a KaspadMessage, live notification, signed attestation, or current SDK balance response.

- Both endpoint source records include original archive row, block ID, exact UTXO commitment, DAA, complete row count and AuthenticatedHistoricalFixtureRoot scope. The receipt also identifies the pinned original archive source-receipt SHA256, original v2.3.0 commit, pinned rpc.proto SHA256 and canonical sorted exact watch-address roster. Different watch queries are bound separately even when their UTXO payload is identical.
- For nonempty watched UTXO changes, utxosChanged contains exact serialized original v2.3.0 protowire.UtxosChangedNotificationMessage bytes as hex with SHA256. Each RpcUtxosByAddressesEntry contains canonical address, full transaction ID + output index, exact amount, script version and hex, accepting DAA, coinbase boolean and covenant ID when present. Proto3 default fields are omitted, and verbose data is not invented. A same-outpoint metadata change is paired in both the removed and added sets as required by the original processor grouping. Payload lists are sorted by full outpoint bytes for deterministic encoding, not claimed as event arrival/order. Empty watched UTXO changes emit null rather than a fictitious empty indexed event.
- If the endpoint DAA values differ, virtualDaaEndpoint contains exact original VirtualDaaScoreChangedNotificationMessage bytes for the target DAA and its SHA256. This is an endpoint projection, not an assertion that an actual DAA event was observed or that it preceded/followed UTXO notification.
- Unchanged outpoints that change snapshot maturity appear only in maturityDiagnostics. They are not fabricated added/removed UTXOs.
- receiptSha256 is the SHA256 of the compact UTF-8 JSON object in the receipt field, with fixed emitted key order, canonical watch roster and no extra whitespace. It binds the provenance and all payloads/diagnostics. It is integrity metadata only, not a credential/signature or proof of current authority.

actualNotificationOrderKnown, actualTransportFramesObserved, currentAuthority, ownershipVerified, liveBalanceAvailable and persistentWrites are always false. The previous order/scan reconciliation command remains separate and unchanged.

## Verified historical examples

On the real original 4996→5000 roots: 6 actual added outpoints, 2 removed outpoints, zero paired common metadata changes and 3 separate stasis→pending diagnostics. The exact original-schema UTXO payload is 1,836 bytes (SHA256 1a42fc4874963bd7cb7ce1935972f670f2aba14ad314f143056e8abbf19e2717); the endpoint DAA payload is 088427 (4996). Reverse: 2 added, 6 removed, 3 pending→stasis diagnostics, exact 1,836-byte payload SHA256 974f6468bddabc5c63464388c14693849ebd961489141f472f99fb6309213b72, DAA endpoint 088227 (4994). The complete historical receipts hash differently.

The independent test constructs protobuf text from the original complete archived row receipt and old independently verified event result, encodes it using the exact original pinned rpc.proto with protoc, compares every emitted native byte, decodes and re-encodes the payload. Same-root, absent watch, watch-order independence, repeated receipts, watch-roster receipt binding, original event/reconcile commands, unsynced node refusal, all invalid scope/refusal cases and unchanged cold files are checked. Unit tests also compare an independent protoc synthetic default/zero/covenant byte vector, verify paired common updates in both sets, and ensure maturity-only events emit no UTXO payload.

## Reproduction

Required existing local paths:
- BLOOD: absolute Blood 0.0.22 compiler with its native toolchain/runtime, and PROTOC (or protoc on PATH) for independent original-schema encoding.
- RECONCILE_STAGE: exact retained stage of the previous verified native wallet reconciliation CLI. stage-pins.json locks its 173 prior source files and package roster, without copying any store or compiler cache. The prior wallet-reconcile-cli source package's test.sh can recreate that stage first if needed. This new script itself does not build a node, provision a store or copy a larger corpus.
- NODE_CHECKOUT: pinned Blood-Kaspa e92799b88f240d2413a6d310ac3ae37d7d09b0a5; RUST_CHECKOUT: original Rusty Kaspa v2.3.0 2607c4629fe3eddad4e957247c6955358fc96e04. The stage checks six original RPC model/schema/conversion SHA256 inputs and the existing Blood wallet-index-rpc canonical protobuf primitives, which are reused by exact source slice and private namespace rename.
- OLD_PREFIX, NEW_PREFIX: exact existing original row4996 and row5000 historical persisted prefixes; TN10_PREFIX: the existing verified unsynced local node prefix. cold-source-sha256.txt enumerates the exact 165 cold fixture files checked without mutation.
- WALLET_MANIFEST: original wallet-readonly-cli fixture-manifest.json; EVENT_RECEIPT: exact earlier wallet-watch-events verification.json; ARCHIVE_RECEIPT: already-materialized original source-receipt.json (SHA256 67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53); RECONCILE_RECEIPT: earlier native wallet reconciliation CLI verification.json. All receipt hashes are checked before testing.

Run ./test.sh. Fresh isolated source stage and compiler database, check/lint and both VM/native unit-test engines, actual native CLI build, cold read-only subprocess tests, independent protobuf comparisons and compile-only outsider visibility probes. No full archive corpus copy/materialization, full node builds, live subscriptions/peer connections, real wallet, signing, funds, or repository writes.

Pinned originals: [proto schema](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/rpc/grpc/core/proto/rpc.proto#L98-L115), [UTXO changed notification and repeated entry](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/rpc/grpc/core/proto/rpc.proto#L534-L543), [DAA endpoint notification](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/rpc/grpc/core/proto/rpc.proto#L744-L746), [original conversions](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/rpc/grpc/core/src/convert/tx.rs#L100-L111). Protobuf byte comparison is against actual original schema protoc, not a full Rust SDK/node execution or observed network event.
