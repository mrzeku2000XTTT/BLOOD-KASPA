# Existing scoped RPC dispatcher: bounded persistent local pipe

A strictly local, native persistent pipe consumer of the **existing** scoped RPC parity dispatcher. No socket, HTTP/2 listener, current node state, new store, public peer, transaction propagation, signing, key, funds or current authority. Existing current and archive route selection, exact protobuf/gRPC record serialization, immutable source proofs and current unsynced behavior are unchanged. The extra local framing below is not an official Kaspa network protocol.

## Explicit bounded transport

One process receives one route identifier: the exact current route or the exact qualified archival read-identity path. The original current genesis-only adapter is reused; the archival route opens the exact clean sealed historical session. A request window uses a four-byte unsigned big-endian length followed by the coalesced official gRPC records. The length is bounded to the existing 65,616-byte stream limit (16 records, each at most 4,096 bytes plus five-byte frame).

The local response is one status byte and four-byte big-endian length, followed by complete official framed responses on success. Status 0 means success; status 1 malformed or response-cap refusal; status 2 unsupported/stale scope. Status 1 or 2 always has length zero, so no partial protobuf response can escape a refused batch. These status bytes are local IPC control, not upstream gRPC wire status. An incomplete outer length/payload at EOF, invalid outer length, or a 33rd outer batch terminates with a local error and no incomplete-batch output. The process permits up to 32 complete bounded batches and then accepts only EOF.

The native reader uses std.sys.Stdio.read_in_max with the exact remaining header/body count, never prefetches the next window, and refuses oversize length before allocation. It delegates the complete batch to the existing scoped dispatcher, which already checks the original message/call cap, duplicate IDs, stale scope, and rebinds actual archive state before response. The blocking native write_out of the complete response is the backpressure boundary: another batch is neither read nor allocated before that write completes. A client may explicitly retry a refused read-only batch using the same IDs in a new bounded window. IDs are only unique within a window, not a global transaction or side-effect deduplication mechanism.

This is one current or archive session in one private process, not a multiplexer or production concurrency protocol. A transport write interrupted by death/disconnect may expose an incomplete successful frame; the receiver must require the full outer frame before considering success. Refused batches never contain protobuf payload bytes. No hardware power-loss or network congestion guarantee is made.

## Actual Linux pipe evidence

Seven persistent native pipe processes plus three separately compiled private fixture writer processes. Independent official protobuf oracle and existing exact current parity fixtures; every returned inner official response is byte-equal and round-tripped through official protoc.

- A real current pipe process stays alive before and throughout archive row220→222→221 changes; all original 14-reply parity batches remain byte-identical and unknown Custom450 bodies return the original typed refusal. No current admission occurs.
- Fragments of the outer length and first inner frame yield no premature output. The first complete archival batch contains 16 original full blocks. Its exact 35,648-byte response (gRPC records only) exceeds the **actual kernel 4,096-byte stdout pipe**.
- The harness withholds output reading. Linux FIONREAD reports the pipe completely full, and exactly 82 bytes of the complete next input window remain unread on the stdin pipe. The process stays blocked over a 180ms hold with these same exact queue lengths. After draining the first response, the second already-queued request yields its exact chain response. No extra response appears.
- A valid-first/forbidden-last archived batch and duplicate request IDs yield status-only zero payload, with explicit same-process retry and same IDs returning exact valid responses. A valid but oversized historical chain reply also yields zero payload; bounded retry works.
- Sequential separate fixture writer changes equal-root selected sibling while the archive pipe awaits another input. The old sealed process refuses both attempts (no fallback), new scoped process emits the exact original sibling data. Original current process continues without promoted data.
- Incomplete length EOF, incomplete payload EOF, length cap and 33rd outer batch all fail without incomplete/extra output. Every read/retry/refusal asserts the three original archive files remain byte-identical.

**10 actual native processes, 42 successful windows, 6 status-only zero-payload refusals, 115 exact official inner response messages**. Four separate outer-protocol terminal refusal checks. Existing inner 4,096-byte response and 16-call caps preserved. See VERIFICATION.json for actual OS queue evidence, exact response digests and staged source pins.

## Reproduce

Blood 0.0.22, staged Clang/LLVM19 and exact Rust reference commit 2607c4629fe3eddad4e957247c6955358fc96e04, official protoc/vtkprotoc-pv5.13, Linux F_SETPIPE_SZ and FIONREAD. This source-only verification stages exact previous owners, checks/lints/tests original dispatcher plus local framing, builds the local pipe executable and separate private fixture writer, then runs the actual OS pipe tests under a new user/network/PID namespace. The test intentionally reduces the kernel pipes to 4KiB, preserving all existing message bounds.

```bash
python verify.py --blood-port /path/to/BLOOD-KASPA/blood-port \
    --rust /path/to/pinned/rusty-kaspa --blood /path/to/blood \
    --receipt /path/to/private-receipt.json
```

Optional --accepted, --join, --partition, --prior, --crash, --query, --rpc, --dispatch locate the exact previous source-only packages. No external fetch, current network, or live database access.
