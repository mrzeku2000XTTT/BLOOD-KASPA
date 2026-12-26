# Native live archived state RPC after one-stream IBD + SMT

Additive native read-only private-loopback service over the real original
Custom450 archived row320 state, after the existing actual one-stream
459-message original reconstructed archival proof, trusted data, UTXO,
KIP21 SMT, ordinary header and body retrieval. The same running native
client PID that receives and validates all actual wire records and durably
applies archived state binds an additional local h2c RPC listener. The
remote original archived state is not injected as a fixture/table into the
receiver. `archive-live-state-reader` opens the exact actual durable state
and its independently checked current-active archived generation. This is
historical state only, not current Kaspa mainnet/Testnet10 state, current
balances/pricing/spendability, live-node sync, public peer, physical
pruning, or original recorded historical peer traffic. Original archive is
explicitly skip-PoW; historical PMT supplement remains necessary; no
current authority. No signing/broadcast/mining or real funds.

## Architecture and authority

- Reuse frozen `archive-live-smt-ibd-state-loopback` transport+crypto and
  exact original state authority engine. Its prior raw positive actual
  archive witness SHA256 `55fd30c3c52613ab2cdca5b0e55dea471b7abcc4e22fb3d4bbcb3448a84ff580`.
  Actual current run uses actual sent/received 459 raw envelopes, exact
  previous native transcript and verified full original KIP21 shortcut and
  cryptographic proof before ordinary traffic and durable state.
- Staged-only deterministic transformation of the prior two handoff
  functions: their entire verified gate bodies preserved, successful
  return now additionally holds already-sealed `Complete`, verified
  reopened `IbdStatus`, prior bundle anchor and existing JSON response.
  Original public functions still delegate to those exact helpers. No
  alternate replay/writer, no caller booleans, no exposed authority. New
  `apply_live_smt_reader` calls that exact one actual gate, then uses
  the existing `open_archive_reader`; does not replay whole body engine
  again or mint from raw input alone. `LiveArchiveService` opaque.
- Reuse byte-exact existing storage reader's `storage_reader.blood`,
  `reader_gate.blood`, `app/query.blood`, existing pure parser and JSON
  rendering functions. Reader verifies actual original canonical state
  against the original proof and disk root, then handles direct outpoint
  lookups and bounded sorted-key pages (read-only). Same sealed proof
  and state generation pins required in every tape. Reopen verified
  proof and recheck archived active pointer before and after each serialized
  connection. No concurrent external writer supported; this is not a
  cross-store concurrent transaction lock or remote service authorization.
  Native read-only handler has no Fs or write effects. Eight local
  connections, one stream/tape each, bounded deadlines and complete response
  withheld until valid client half-close. No partial batch output on bad
  operation or duplicate tape.
- Dedicated literal `127.0.0.1` ephemeral listener in fresh verified private
  network/PID namespace (only lo, no routes/discovery/DNS/external socket).
  Current `/protowire.RPC/MessageStream` and all unrelated paths deliberately
  unimplemented. No balances, mempool, spendability or write methods.

## Local RPC contract (existing historical reader schema)

No duplicate Kaspa protocol/wallet protobuf schema. Custom scoped h2c gRPC
method `/blood.archive.v1.StateArchive/QueryBatch`, request message payload
is **the existing** binary archive reader query tape `KBAQR001`; reply is
one UTF-8 newline-delimited JSON message using **the existing** exact
read-only state reader results, not protobuf `protowire.RPC`. Existing
`archive-live-state-reader/make_query.py` generates request bytes. This
specific lab method uses gRPC record framing for custom binary/JSON
serialization rather than declaring a new official protobuf schema; a
standard HTTP/2 binary client can consume it.

Tape: eight magic bytes, exact 32-byte proof generation, exact 32-byte
state generation, little-endian u16 query count, then typed requests
(1 status; 2 exact canonical transaction ID32 + index u32; 3 offset u32 +
limit u16; little-endian numeric values). Max 2,048 bytes, 1–32 queries,
page size1..128, total requested page rows≤1,024, 524,288-byte final reply
bound. Exact existing canonical ordering by 16 physical shard prefixes
and canonical outpoint key bytes; no authoritative current balance.
Returned status and every lookup/page include proof/state generation,
exact original block row/id/root/sequence, totalRows, ordinal page cursor,
`archivalOnly:true`, `currentAdmissionAllowed:false`,
`currentSpendabilityKnown:false`. Null missing outpoint is an archived
snapshot lookup result, never a current balance. Current wallet service
not implemented by this route.

Historical row320 original root
`7524f943ed2312e2395236e0b86ce33a59ba7b225a71650a554f0e2f6ea693c1`,
sequence `3e49d1335e17301a0e36d3400a1818b18920f9664f0fe11950a0d7381094067d`,
422 UTXOs; original archival joined identity
`de3ac3085990084ee893028a8a03fa568cb4cc876ea64dd8ad937c07553d4778`.
Physical durable proof/state objects expected exact frozen independent
prior original archive oracle (8+35 files, unchanged by read-only calls).

## Reproduce

Verified Blood0.0.22, native LLVM/Clang19, original official schema protoc,
Python isolated harness and curl HTTP/2 prior knowledge. Source ledgers
verify previous live SMT/state gates and read-only reader plus independent
physical and original row oracle; deterministic staged-only adaptations
listed above. Consumer binary and input set do not contain complete
original 171 important received response envelopes raw/hex. No actual
RPC expected rows/response tape provided to native peer consumer.
Independent separate curl process sends queries only after verified native
state and actual same PID RPC readiness, compares all typed rows, rebuilds
original archive MuHash independently, verifies all actual peer records
against pinned original wire schema and prior raw capture, and compares
exact immutable durable physical bytes for every request case.

```sh
python verify.py --blood /verified/blood --native \
 --receipt /private/verification.json \
 --capture /private/actual-rpc-rows.jsonl \
 --retain-runtime /private/isolated-live-rpc
```

Use only a fresh private test workspace, `TMPDIR` inside it and the verified
native toolchain. No executable/database/private runtime folder included in
source package. No public service, no current wallet usage or funds.

## Measured native verification

Actual isolated native producer PID2, native peer receiver/state applier/
local read-only RPC service **same PID3**. All 459 actual application
records match independent pinned official protoc and earlier actual raw
capture, including actual producer-observed requests; new actual packed
wire SHA256 `41e4c462ced116738b1bf05a6779923738872dbf2d69796900874317c4c51684`.
All eight independent real curl HTTP/2 prior-knowledge gRPC connections
(PIDs463..470) passed. Actual full query: 14 records, 125,116 wire bytes,
seven outpoint lookups (including known missing/wrong index), six pages
(including four covering all422, end page and cross-shard boundary), and
status; every typed original row equals independent original public
archive reconstruction. Full paged original MuHash independently
recomputed; raw sorted canonical row preimage SHA256
`b56519f12c1b2b8ae4e3193f04396e02cddb5ca03c78dca1052270edb0d58425`.

| Actual case | gRPC status | Result records |
|---|---:|---:|
| All422 original rows + lookups/status | 0 | 14 |
| Exact pinned status | 0 | 1 |
| Wrong proof generation | 9 | 0 |
| Wrong state generation | 9 | 0 |
| Atomic invalid page following valid status | 3 | 0 |
| Malformed truncated tape | 3 | 0 |
| Second duplicate message in one call | 3 | 0 |
| Current official `/protowire.RPC/MessageStream` | 12 | 0 |

All six negative responses had zero application body bytes. All 43 actual
live-created files (8 proof + 35 state) match the independent original
physical oracle **unchanged after every RPC case**. Checked 171 significant
prior received raw and hex envelopes absent in producer and consumer
binaries and consumer inputs. Five package checks/lints clean, three VM
and three native-release selected declarations pass, external compiler
forged-service and sealed-path write refused. Source ledger exact23 and
staged exact363 files. Receipt and actual complete positive JSON lines:

- `VERIFICATION.json`: SHA256 `8d73fadc11f92740ad6522d87aad353615d143b311d5311a52e2175c04621936`
- `ACTUAL-RPC-ROWS.jsonl`: SHA256 `7fed82b226ac46f8270f5d512f33d2211a1419516616dce4f16192fb0f8476cd`
- `SOURCE-SHA256.txt`: SHA256 `6fd1896f2a73d7f04e444b2f49a9608d27b4372ca2986993f0315a11dba7b16e`
- `STAGED-SHA256.txt`: SHA256 `03ef8d9d747ee1235a172021f5e1224ea94ff8b6a837a1a115ae8974fdfe8798`

No new current-state admission, current spendability, public peers or
live current sync. Existing earlier depth/virtual-reorganization
integration is a distinct additive native test and not claimed here.
