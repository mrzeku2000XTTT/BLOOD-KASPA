# Existing node RPC dispatcher + scoped qualified historical read handler

This additive source-only extension joins the exact existing Blood Testnet-10 genesis-only RPC parity dispatcher with the previously verified cold qualified Custom450 archive reader and official protobuf projection. It deliberately does **not** add network transport, a second database, current authority, live consensus, or change Grok's separate general current RPC work. Current node remains unsynced/genesis-only.

## Existing owner and envelope contract

The existing kaspa.rpc_parity.dispatch and kaspa.rpc_lab.Reply implementations are staged byte-identically. They authenticate the actual previous independent local TN10 genesis capture and apply the existing blocked-evidence queue test. Existing GetInfo/GetSyncStatus/chain-info/estimate behavior remains exactly as before. The source graph reuses the exact already staged archive owner dependencies whenever their source bytes are identical: header, block-work, PoW, transaction, body, reward, genesis and wire decoding. Only manifest aliases and capabilities are normalized; there is no copied competing persistent format or algorithm. The original current network entrypoint is excluded; the pure local dispatcher and exact previous capture evidence are used.

The additional scoped dispatcher is in the existing RPC parity owner:

- Exact /protowire.RPC/MessageStream path still delegates to the original current dispatch, **regardless of whether archival files exist or are corrupt**, and never promotes a Custom450 archived block. The native local route does not even open those archival files.
- Exact /blood.archive.v1.ChainArchive/MessageStream_<64 lowercase read-identity hex> route requires a matching opaque cold ReadSession from the existing archive owner. Its already-verified GetBlock/GetVirtualChainFromBlock protobuf projection is used; failures never fall back to current. A stale same-root sibling identity does not authorize a new read.
- Existing 4,096-byte per-message limit and 16-call limit are maintained. Instead of widening them, even the valid 4,694-byte row220 genesis-to-tip chain response refuses. The original grpc-record module's frame/deframe and inspect functions handle the bounded local records. No HTTP/2 socket or new server.
- Local envelope batch parses and bounds all exact coalesced records, rejects duplicate message IDs, and retains responses until every message succeeds. A forbidden or malformed trailing request cannot emit a partial batch. Final archival session identity is reverified before returning bytes. The existing serialized private state contract remains; this is not a production concurrent stream or cross-store lock.

The separate fixture-only writer creates the exact archived generations 220→222→221; it is never included in the local dispatch entrypoint. The actual current adapter always uses the independent earlier TN10 capture, not archive proof or caller-created current authority. Query binary has only Fs/Env/Stdio capabilities; no network capability. Scoped current behavior is preserved, including unknown archived Custom450 body returning the existing No authenticated local block typed error and unsynced status.

## Results

A fresh standalone native process takes an explicit route string and bounded uncompressed gRPC record file, returns exact coalesced official protobuf response records on stdout or a local refusal with no stdout. The Python oracle reads the original pinned current parity fixtures (all 14 original responses, including 3 actual Rust comparison values) and official source-derived archive oracle, then independently uses protoc and compares every full message and record. Each read/refusal verifies the exact existing three private archive files before and after, with no mutations.

- **35 native subprocesses, 98 byte-exact official response messages**, all schema roundtrips. Three separate fixture writes, 32 local dispatch invocations.
- 70 previous exact current parity responses unchanged across five batches (before archive exists, after three archived generations, after archive copy corruption); 3 current Custom450 GetBlock requests return the original typed unauthenticated-local-block refusal. Existing current sync flag remains false.
- 9 complete original archive block replies (18 exact transaction projections), 3 header-only, 9 selected-chain-relative replies, 4 typed unavailable archive/optional requests.
- Actual equal-root sibling row222→221 changes selected path, and both original scope identities are distinct although UTXO and sequence commitment are equal. Prior generation route and wrong generation fail.
- All three valid historical genesis-start chain responses exceed the original 4,096-byte RPC message bound and refuse. Invalid route, oversize/compressed/truncated records, duplicate IDs, excessive calls, unsupported current chain, current or archival forbidden writes and corrupt archive input refuse without partial response or disk mutation.

No actual current public peer, network listener, live consensus, wallet, signing, key, funds or current UTXO authority. The response equality is for bounded historical projection and the existing authenticated local TN10 genesis-only contract, not full current RPC behavior. All source algorithms from existing current and archive packages are unchanged. See VERIFICATION.json for all exact source pins and actual message digests.

## Reproduce

Verified Blood 0.0.22, staged Clang/LLVM19, official Rust commit 2607c4629fe3eddad4e957247c6955358fc96e04 and protoc/vtkprotoc-pv5.13. Fresh independent private namespace; no external data fetch. Source-only staging builds the existing pure current owner, local scoped dispatch, and separately fixture writer. It validates current parity owner tests then runs the actual local record envelope checks.

```bash
python verify.py --blood-port /path/to/BLOOD-KASPA/blood-port \
    --rust /path/to/pinned/rusty-kaspa --blood /path/to/blood \
    --receipt /path/to/private-receipt.json
```

Optional --accepted, --join, --partition, --prior, --crash, --query, --rpc override earlier exact staged package paths. The staged source ledger documents pure manifest capability reductions and identical dependency aliases; no original package mutation.
