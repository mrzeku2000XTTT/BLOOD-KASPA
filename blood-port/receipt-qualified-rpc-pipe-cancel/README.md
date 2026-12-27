# Existing local RPC pipe: cancellation-safe complete response boundary

A source-only receiver-side framing gate and actual process-cancellation regression for the **unchanged** previous scoped RPC dispatcher and local persistent sender. No new RPC method, current authority, transport listener, store, signing, funds or external peers. The outer response is the previous private IPC status/length wrapper; not an official network transport.

## Complete response gate

The existing sender buffers a bounded batch before exposing any official protobuf payload, then writes it to a blocking local pipe. A process interruption can still leave physical bytes of a successful response in the kernel pipe, potentially containing whole valid-looking gRPC messages. The new pure complete_pipe_response receiver refuses to expose any inner bytes unless the entire outer frame is present and all inner record boundaries are complete.

The existing 65,616-byte batch payload, 4,096-byte inner record and 16-call limits remain unchanged. An incomplete header/payload, invalid code/length, trailing bytes, empty success, compression or incomplete inner records, or excessive record count refuses. Malformed/unsupported response statuses are valid only for exact five-byte status frame with zero payload. The pure API distinguishes incomplete, invalid, status refusal and complete payload. A separate bounded native receiver command consumes stdin to EOF and emits only the complete validated payload, never an incomplete prefix. This gate is a transport framing check, not proof of official protobuf semantic contents or current authority; the client must still correlate the complete response with its original request and scoped identity.

The sender does not attempt exactly-once delivery across process death: a valid partial payload can physically exist and must be discarded by the receiver. Retry is an explicit read-only operation on a fresh process at the same exact qualified identity. If the archival active identity has changed, even to an equal-root sibling, the old scope refuses; a new verified scope is required. Current genesis-only parity stays independent.

## Actual cancellation/replay evidence

Two private native sender children are deliberately killed only after the actual Linux kernel stdout pipe is full at 4,096 bytes and the entire next input window remains unread for a 180ms hold.

| Route | Exact intended outer response | Actual captured prefix | Already complete inner records | Queued next-input bytes unread |
|---|---:|---:|---:|---:|
| Current TN10 genesis-only | 7,701 bytes | 4,096 bytes | 8 | 474 |
| Qualified Custom450 historical | 35,653 bytes | 4,096 bytes | 1 | 82 |

Both actual subprocesses exit with SIGKILL (-9). The captured prefix is byte-for-byte the start of the independent official expected response, not synthetic truncation. The actual separate native complete-response receiver rejects both and emits zero payload, even though the captured prefix has complete inner records. No raw response captures are written or published; the test keeps these bytes only in memory, retaining source-only receipt hashes and lengths.

A fresh sender at each unchanged identity returns the complete exact original batch and the next queued batch when explicitly resubmitted; independent official schema roundtrip confirms 47 exact fresh-replayed inner messages (16+14 current, 16+1 archive). Receiver then emits their complete exact framed payload. The same current process retains exact original parity after historical initialization and sibling movement, including no current admission of the archived sibling.

Native status-only malformed and unsupported late-batch replies produce no protobuf payload. A complete success with trailing byte, nonzero error payload, extra byte after status-only response, or compressed inner record refuses without output. The existing archived state is moved only by the separately compiled fixture writer, sequentially while read pipes wait for a new batch. Old open pipe and fresh old route refuse after equal-root row222→221; newly pinned row221 scope returns exact original body and selected-chain replies. Every query, receiver check, cancellation and retry compares original private storage files before and after.

**27 actual native processes**: six sender processes, eighteen receiver invocations, three separate fixture writes; two actual SIGKILLs; 47 exact fresh replay messages. No state modification by read operations, no raw captures published. These are controlled local process interruption tests, not real hardware-power-loss, interrupted network transport interoperability, exactly-once delivery, arbitrary current consensus, or live synchronization.

## Reproduce

Verified Blood 0.0.22, staged Clang/LLVM19, original Rust commit 2607c4629fe3eddad4e957247c6955358fc96e04, official protoc/vtkprotoc-pv5.13, Linux F_SETPIPE_SZ/FIONREAD. Fresh owner-only tests, native unchanged sender, separate bounded receiver and private fixture writer, all isolated local children under distinct user/network/PID namespace.

```bash
python verify.py --blood-port /path/to/BLOOD-KASPA/blood-port \
    --rust /path/to/pinned/rusty-kaspa --blood /path/to/blood \
    --receipt /path/to/private-receipt.json
```

Optional --accepted, --join, --partition, --prior, --crash, --query, --rpc, --dispatch, --pipe locate exact previous staged source-only packages. The verifier does not fetch anything or read a live node wallet/database. VERIFICATION.json holds source fingerprints and actual cancellation/replay observations.
