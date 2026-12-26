# Bound archived P2P on-demand reader from the same running native state

Actual native Blood peer receiver and state applier becomes a new local
read-only **P2P** listener after its original 459-message h2c archive IBD.
Use the frozen same-run original compact proof, trusted context, UTXO,
KIP21 SMT, ordinary headers and bodies, contextual depth, virtual
selected-path/reorg proof and durable archive state. Then connect a third
independently built native process to this same already-running receiver
and retrieve canonical historical headers and blocks on demand using
actual Kaspa message types. The serving process receives no original
producer-only body/UTXO/trusted/SMT fixture or on-demand response fixture.
This is **original Custom450 skip-PoW archival** state, not current
Testnet-10 or mainnet authority, actual historical captured peer exchange,
public node capability, transaction submission, discovery or production
sync. No public network, real funds, mining, signing, or current-state
writes. The previously verified custom historical RPC branch is separate;
this package verifies a distinct, actual read-only P2P listener with the
latest depth/virtual gate and never claims both interfaces here.

## Exact re-use of native authority

`archive-live-smt-depth-virtual` frozen prior stage already retains sealed
`Complete.history`, constructed only from actual previous full joined
archive validation (`kaspa.archive_ibd_gate.verified_history(p)`). Its
prior original source and depth/virtual gates are unchanged. Stage-only
adaptation to successful existing `apply_live` and `apply_live_smt` returns
additional previously sealed `Complete`, checked `RangeDepthReview`,
verified reopened same-scope `IbdStatus`, and previous anchor. Their
entire authority gates and previous writer unchanged; original public
APIs remain wrappers. No second ordinary replay or duplicate engine.

New `ArchivePeerService`, `ArchivePeerView` and bounded request session
are not raw-only issuers. Bind only after exact proof/state check-point
reopen, exact known original p206 and high320 block/root/sequence,
original archive scope and exact verified depth range (115 received
original rows, selected path of42, complete retained supplement, no
current). The completed original `History` has 321 blocks;
only 115 actually received original range blocks plus proof/trusted point
206 are eligible to read. The service pre-indexes canonical original
`History.Block` values (not encoded response bytes) and actual received
order. Build 42 reachability masks from previously sealed original
depth review, compare selected parent path to original body History,
ensure ancestor masks monotonic and complete endpoints; verify archived
state has 422 exact original UTXOs at high320.

A header range request accepts only selected-chain low/high bounds on
that verified path. For a subrange, filter original received order by
reachability past(high) minus past(low), preserving exact order. Native
canonical header encoder operates on stored verified `header_preimage`,
then independently decodes the produced protobuf header and checks exact
canonical hash/preimage/merkle root. For `BlockMessage` reconstruct from
original verified header plus retained original canonical transaction
messages in `BlockBodyMessage`, re-tag each nested transaction as field2
and independently decode/verify exact canonical header, all transaction
preimages, IDs, full hashes and Merkle root before emitting. Every
requested ID is validated before any reply is emitted. No pre-baked
response envelope from the upstream original witness is used.

Serialized private read-only service reopens prior proof and exact
archived durable state before and after each independent connection;
recheck exact proof/state digest, row320, root and sequence. No supported
concurrent external writer; no claimed cross-store transaction lock.
Only bounded archive reads; no state mutations by any query.

## Scoped protocol

Exact upstream Rusty Kaspa v2.3.0 pinned protobuf `p2p.proto` and
`messages.proto`. Dedicated explicit read-only lab agent/peer IDs,
network string `kaspa-devnet-bound-archive-reader-lab`, **not** public
Kaspa Devnet identity; `services=0`, no address, `disable_relay_tx=true`.
Native v11 Version/Verack/Ready and matching Ping/Pong; literal
`127.0.0.1`, fresh isolated private network/PID namespace with only lo,
no discovery or external routing. A bounded actual independent requester
connects to `/protowire.P2P/MessageStream` on the new ephemeral listener.
Supported actual official application messages in this explicit lab:

- `RequestHeaders` (45), `BlockHeaders` (41), `RequestNextHeaders` (42),
  `DoneHeaders` (43), all route0. 24-header bounded chunks, explicit
  continuation after each chunk including final. Equal selected bounds
  return Done; other range endpoints unsupported.
- `RequestRelayBlocks` (10), original read-only block retrieval response
  `BlockMessage` (2). Nonzero monotonically ordered request IDs, response
  route exactly request ID; 1..8 distinct known archive block IDs. No
  transaction/block announcements, peers/addresses or request submission.
- 24 requests per connection, 262,144-byte per-message bound, seven
  private sequential bounded connections. Unknown body IDs, duplicate
  body IDs, malformed route, premature continuation and non-selected
  bounds fail closed, current/discovery types unsupported. No live peer
  admission, advertised status, current pruning/UTXO proof, consensus
  validation of new blocks, automatic requests, network mining or relay.

Independent oracle uses pinned public source gzip SHA256
`b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970`
and official protoc canonical reconstruction. Full p206→320 original
115 rows; selected subrange313→320 original 6 rows; equal high320;
four original block requests (206,213,320,212) with exact original
header and transaction encodings, routed701/702. Original point206
trusted body and actual received multi-transaction ordinary bodies,
including a DAG-future row excluded from the selected path. Independent
requester input contains **only outbound request bytes and expected
response SHA256/schema/route/count**, not response bytes, and native
requester independently parses exact headers and body Merkle roots. The
independent external harness checks actual request/response raw logs on
both sides and independently runs official protoc on actual wire records,
compares against original source-derived exact expected messages, and
checks physical immutable archive proof/state file bytes after every
connection. No producer-only expected bytes given to the serving process.

## Reproduce

Blood0.0.22 pinned verified native Clang/LLVM19 and protoc; set separate
private TMPDIR and use an explicit fresh isolated workspace.

```sh
python verify.py --blood /verified/blood --native \
 --receipt /private/verification.json \
 --capture /private/actual-on-demand.json \
 --retain-runtime /private/local-archive-reader
```

Prior source graph and deterministic staged adaptations checked separately.
No compiled binary, archive database, generated request file, or test
scratch shipped. Actual archive read-only protocol only.

## Measured native result (frozen)

Native archived source producer PID2, original native receiver/state
applier/retained depth+virtual verifier/new P2P reader **same PID3**.
Actual prior 459 application records matched the previous actual raw wire
and official protoc exactly (packed SHA256
`41e4c462ced116738b1bf05a6779923738872dbf2d69796900874317c4c51684`).
Actual independent native requester PID463 retrieved full115 and narrower
6 header rows (121 total), equal-bound Done, and four original exact
`BlockMessage` responses containing seven transactions after same-process
state validation. Eleven actual requests and thirteen actual responses in
this independent positive session. All original covered header/transaction
preimages and Merkle roots re-encoded and independently decoded; both
native sides' actual application logs matched independent official schema
oracle byte-for-byte.

| Actual independent connection | gRPC status | Requests | Responses |
|---|---:|---:|---:|
| Full and narrower original range + exact four block reads | 0 | 11 | 13 |
| Known + unknown block request (atomic refusal) | 3 | 1 | 0 |
| Duplicate block request | 3 | 1 | 0 |
| Early header continuation | 3 | 1 | 0 |
| Known off-selected-path header range | 3 | 1 | 0 |
| Wrong nonzero header route | 3 | 1 | 0 |
| Address discovery unsupported | 12 | 1 | 0 |

Each native requester separately connected, actual matched Pong, all six
negative cases zero application response messages. Actual 8 proof and 35
state files (43 total) byte-identical to independent physical oracle after
every request session. Actual original high320 root
`7524f943ed2312e2395236e0b86ce33a59ba7b225a71650a554f0e2f6ea693c1`
and original context/virtual receipts unchanged. No relaying announcements
or advertising current authority. All 171 prior significant remote plus
10 on-demand response envelopes absent raw and hex in native roles and
consumer/requester input files. Six packages checked, lint passed (one
inherited copy-marking advice in frozen depth source, no warnings/errors),
4 VM and 4 native-release declarations passed, 2 external compiler
sealed row/history privacy attempts refused. Exact 27 predecessor pins
and 374 staged files verified.

- `VERIFICATION.json` SHA256 `6df4c855a6eaa3e12d4820e6a1455b8c524bd34e83c4c312c5372b9b2008721f`
- `ACTUAL-ON-DEMAND.json` SHA256 `a41da83efc3a3f9c772e0476d17f5bd9f58b43b74d64a18eed45e64f78900453`
- `FIXTURES.json` SHA256 `fa13b51c39984e19c98cbaf186d76a6ed286eb1ccf82130604336dcd6be48698`
- Source ledger SHA256 `31c29f54ac281048afc82524a7ccd61622d0cf35b082a2c8fc504aeb1594b16f`
- Staged ledger SHA256 `e91e752fa70135c60efe53a82c522835dccdedc93aea4f5dc10ac81511e71395`

No current authority or public peer; archival source-only package.
