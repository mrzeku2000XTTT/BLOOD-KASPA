# Independent official Rusty Kaspa genesis read-only data gate

Native Blood client asked a separate **actual checksum-verified official Rusty Kaspa v2.3.0 Linux amd64 process** for pinned Testnet-10 genesis data over genuine HTTP/2/gRPC `/protowire.P2P/MessageStream`, with both v11 and v10 negotiated. The response bytes were decoded using prior native Blood envelope, IBD locator, header and transaction/body codecs and compared against independent original-schema protoc and Python canonical genesis hash witnesses.

**No live chain, mining, transactions/broadcast, consensus admission, real network sync, external peers, Mainnet, funds, keys or public RPC.** Only fresh disposable genesis-only reference state, known public genesis data requests and optional empty address/keepalive replies. This is true mixed implementation **read-only genesis locator/header/body interoperability**, not a general IBD client or compatible full node.

## What Rust actually served and Blood verified

Pinned [messages.proto](../../protocol/p2p/proto/messages.proto), [p2p.proto](../../protocol/p2p/proto/p2p.proto), [locator server](../../protocol/flows/src/v10/request_ibd_chain_block_locator.rs), [header server](../../protocol/flows/src/v10/request_headers.rs), [full IBD block server](../../protocol/flows/src/v10/request_ibd_blocks.rs), [body server](../../protocol/flows/src/v10/request_block_bodies.rs), and [flow registration](../../protocol/flows/src/v10/mod.rs):

1. Real Version/Verack/Ready handshake (remote advertises v11, kaspad:2.3.0, network kaspa-testnet-10; requested protocol v11 or fallback v10), with exact previous typed handshake and gate helpers.
2. Default-route RequestIBDChainBlockLocator (tag 53, empty low/high), actual IbdChainBlockLocator (54) response parsed by prior `kaspa.ibd.decode_locator`; exactly one pinned genesis hash. This is upstream's actual current initial read-only locator flow.
3. RequestHeaders (45, **low=high genesis**) yields DoneHeaders (43), empty, default-route. There is no descendant between these endpoints and **no nonempty BlockHeaders chunk was claimed**. Rust server log confirms actual RequestHeaders. Obtain actual historical genesis header in the next full-block response rather than invent a header.
4. Explicit full-block request RequestIBDBlocks (26) for known published genesis, request ID **23**, real IbdBlock (13) with response ID **23** and zero request ID. Current pinned server still registers this read-only route even though ordinary IBD now requests body-only batches. Native Blood `decode_block` parses the actual header and body, reconstructs canonical header preimage/BlockHash, transaction full preimage/hash/ID, verifies body Merkle binding to header; compares all values to independently pinned genesis witnesses.
5. Current RequestBlockBodies (58) for same known genesis, distinct request ID **24**, actual BlockBody (57) response ID **24**, zero request ID. Native Blood `decode_body` separately verifies canonical coinbase/full hash/ID and Merkle root. Exact order and IDs checked before parsing. Rust's native debug log independently confirms one requested IBD block and one requested block body. Empty Addresses response if Rust asks, no outward address disclosed/discovery. No arbitrary messages, IBD scheduling or consensus validation, and no transaction or block submission.

Expected/public TN10 genesis sources from [pinned genesis.rs](../../consensus/core/src/config/genesis.rs), [canonical tx hashing](../../consensus/core/src/hashing/tx.rs), [Merkle of full hashes](../../consensus/core/src/merkle.rs), and [empty MuHash](../../crypto/muhash/src/lib.rs), independently reconstructed with prior Python oracle + original pinned protoc (libprotoc 3.13.0). The checked-in pure vectors include all four outgoing requests (four exact envelope bytes and routes) and separately rendered 225-byte protobuf genesis BlockMessage. Verified canonical header preimage size **182 bytes**, canonical coinbase preimage size **95 bytes**, exact genesis BlockHash:

- `f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370`
- Full genesis coinbase hash / Merkle root `17341408a5724556504df4d6cf515cbfbb220430dc451c743c22d5e911720c2a`
- Genesis coinbase transaction ID `420e71223b832f15d4d4ad36d0530e4a62ef6c4c18682cad27a9f28743f01057`

These are pinned public values, not mined results, transactions that were sent, or evidence of UTXO/script validation.

## Provenance/reuse and stronger containment

See [peer-rust-reference-loopback](../peer-rust-reference-loopback/README.md) and its PROVENANCE.json for official [v2.3.0 release](https://github.com/kaspanet/rusty-kaspa/releases/tag/v2.3.0), exact [release archive](https://github.com/kaspanet/rusty-kaspa/releases/download/v2.3.0/rusty-kaspa-v2.3.0-linux-amd64.zip) size 49,613,403 and GitHub-published/recomputed SHA256 `f5a1c54264bf7f663c71e3bb015b0224f4f02a19df6ef85f19fae68272c0752a`. Verifier checks archive and extracted kaspad SHA256 `1f5a7f21727488f0b579fd996a6b900c228a01a751fd05d9465c79cce4c80899` before execution, real isolated help/version, flags and exact listener.

Source stages previous official Blood runtime (158 verified upstream Git blobs, 7 deterministic test-only manifest adaptations and six local codec snapshots), previous stream package (8 exact snapshots), IBD session with exact transitive header/body codecs (15 exact snapshots), and 10 additional explicitly hashed prior integration source files checked against INTEGRATION-SHA256.txt. Stages only the verified prior reference client's helper prefix, omitting its old entrypoint/test, so new app owns one entrypoint. Prior packages not edited, no new remote dependency or arbitrary code downloaded at runtime. No duplicate vendor runtime included.

Actual reference processes ran in a **fresh PID plus network namespace** created via `unshare --user --map-root-user --net --pid --fork --kill-child=KILL` with inner Python PID 1. Explicitly require distinct outer/inner network namespace, only `lo` interfaces, empty IPv4 route table and IPv6 routes confined to lo; bring lo up locally via ioctl and verify 127.0.0.1 bind. Recheck isolation before launch/during readiness/after client/after cleanup. Failure of namespace precondition aborts before launch. Kill-child PID namespace protects against lingering processes. Both fresh reference instances separate temp HOME/XDG/data, stripped environment; flags disable outbound/DNS/UPnP/RPC and bind only ephemeral 127.0.0.1, cap memory and threads, no wallet, unsafe RPC, mining or admission flags. Inspect actual sole IPv4 listener and reject any additional listener. Native client only accepts numeric 127.0.0.1 port; gRPC message limits 512 bytes, 8/4096 queue bounds, 2s connect and 8s call; request count fixed four, read interleaving max eight, no non-genesis application payload accepted.

## Reproduce

Linux with unprivileged user, PID and network namespaces; pinned Blood 0.0.22 and native compiler (recorded staged Clang 19). From module root, set TMPDIR to writable scratch:
```sh
# Independently rebuild protoc fixtures, source hashes, check/lint and pure VM:
python3 verify_sync_reference.py --blood /absolute/path/to/blood --protoc /absolute/path/to/protoc
# Explicit, strictly isolated local reference launch from exact verified release:
python3 verify_sync_reference.py --blood /absolute/path/to/blood --protoc /absolute/path/to/protoc \
  --reference-zip /verified/path/rusty-kaspa-v2.3.0-linux-amd64.zip \
  --run-isolated --receipt VERIFICATION.json
```
No network access during verification, no fetching dependencies; prior source packages are required alongside. External official ZIP is not packaged here.

**Recorded result:** 1/1 uncached pure VM original-schema request and canonical genesis fixture test, type check OK/lint zero, standalone native client built. **2/2 actual independent mixed Rust/Blood native data-read runs** (v11 and v10); exact routed responses and canonical genesis identities verified, actual reference logs confirm registered flow and all three applicable independent log witnesses, both clients rc0, both reference processes stopped rc0; fresh PID namespace, no external interface or routes and post-cleanup isolation reverified. VERIFICATION.json records native executable SHA256, official binary/ZIP SHA256, expected genesis identities, exact per-case ephemeral PIDs/ports, reference log witnesses, route markers and close statuses. No compiled binaries, archive, logs, temporary data, or caches retained.
