# Dynamic joint archive: official protobuf historical query projections

A distinct additive native Blood integration. The real isolated on-demand
requester discovers original historical ancestry from actual locator
responses, receives 108 previously unavailable original full blocks, and
constructs the existing sealed skip-PoW archival proof using its original
independently verified local 211-row prefix and the exact separately pinned
local-only row319 companion. It verifies/commits the scope6 joint typed
UTXO and selected-chain physical table. **That same native receiver PID**
then serves bounded read-only official v2.3.0 protobuf projections over
the active verified archived generation. This is not the offline cold
reader, and not a second replay, substitute authority or public node.

The original upstream isolated sender executes the archived proof/UTXO/SMT/
body, retained depth and virtual gates (459 actual application messages).
Two separate actual downstream receiver processes each negotiate and
verify all 146 real original peer messages exactly. The first publishes
scope6 high row320 (422 UTXOs, 109 selected IDs); the second explicitly
applies the prior authorized archival inverse to low row211 (203 UTXOs,
69 selected IDs). A new method is bound to each exact physical joint
manifest hash. The original proof exposes the full bounded historical
header set, not solely the selected chain. In particular row319 is
independently available local historical material, never an acquired
remote block or a selected block.

## Contract

Only the explicit private archival method

`/blood.archive.v1.ChainArchive/MessageStream_<64 lowercase joint generation hex>`

is served, on literal local loopback in an isolated network/PID namespace.
Its messages use the pinned Rusty Kaspa v2.3.0 **official protobuf
KaspadRequest / KaspadResponse** envelopes from
`rpc/grpc/core/proto/messages.proto` and `rpc.proto`. Encode/decode by the
original protoc in a separate client independently checks the actual
response bytes against original public archive data and selected paths.
This is intentionally **not** the normal official current
`/protowire.RPC/MessageStream` service; that route is explicitly refused,
as are another/stale joint generation and unrelated methods. The method
name binds the joint manifest, which binds the exact state generation,
checkpoint, historical block hash, root and sequence. The readiness line
reports both exact generation hashes and independently verified physical
state root. Every serialized request connection uses a fresh verified
active physical map, with full active proof/state rechecked before and
after the connection. Exclusive local-lab operation, not a concurrent
untrusted-writer lock.

Implemented projections:

- **GetBlockRequestMessage** (1025 → 1026), explicit known archive hash,
  `includeTransactions=false`: returns `RpcBlock.header` with every
  original canonical header field, expanded ordered parents, exact
  original unpadded BlueWork, UTXO commitment, sequence, timestamp, nonce
  and hash. Re-hashes the original canonical preimage and for the active
  row compares root/sequence/hash to the verified physical marker. Header
  projection only; no fabricated verbose fields, current status,
  difficulty, children, transaction data, or current timestamp/nonce/PoW
  authority. Unknown hash and requested transactions return explicit
  official-format RPCError (1000).
- **GetVirtualChainFromBlockRequestMessage** (1029 → 1030):
  archived selected-chain hash diff of a known historical start to the
  exact currently selected **archival** generation. Walk the start's
  original selected-parent chain until the verified physical reverse
  map confirms a common ancestor; return removed hashes high-to-low,
  added IDs low-to-high from physical forward/reverse map. No claim
  current virtual authority. `includeAcceptedTransactionIds=true` and
  optional confirmation counts return explicit RPCError; unknown hash
  returns RPCError. A non-selected local historical sibling or an
  original header outside the active selected suffix may be an explicit
  start hash. Row319→320 has common316, removed319 and added320.
  Low211→high320 adds40; querying high320 after inverse removes40.
- Other methods including submission, current DAG status, unrelated
  route, incorrect joint generation and normal official current RPC
  route are refused. Strict canonical bounded varint reader; unique
  nonzero request IDs, 16 messages per connection, ≤4096 request bytes,
  ≤524288 total response bytes. Responses are buffered until a successful
  half-close. Invalid/duplicate request after a valid request sends no
  partial application responses. No signing, broadcast, transaction
  creation, mining, balances, current funds/spendability or state
  synchronization.

Only private QView, parser, issuer and serving functions. Existing opaque
ArchiveProof and scope6 original physics/manifest/map verification are
reused byte-for-byte; no external authority manufacture. Existing
scope6 file codecs and previous source untouched. Stage adds a new query
module and service, permits two extra explicit run-query/reverse-query
actions, and adjusts the existing upstream lab connection count to two.

## Reproduce

Blood0.0.22 + verified native LLVM/Clang19 and pinned original source
archive, protoc (or vtkprotoc-pv5.13), curl with HTTP/2, Python, and
isolated user/network/PID namespace. Use a fresh private TMPDIR; no
public interfaces. `verify.py` builds the source graph using the previous
exact scope6 stager, or accepts `--base` pointing to that exact original
staged graph. It verifies source and staged ledgers, VM/native parser
tests and external compiler seal refusal, builds actual native roles,
then runs independent actual two-process discovery-to-query harness.
Prior exact producer and independently generated input may be reused.

```sh
python verify.py --blood /verified/blood --scratch /private/new-scratch \
  --receipt /private/verification.json --capture /private/actual.json
```

Optional `--base /private/exact-scope6-stage` and
`--prior-roles /private/verified-role-inputs` (pinned prior native producer
and original input/plan directories) avoid redundant compilation. Prior
source-only generator materializes only a missing independently pinned
compressed original typed-state reference receipt. The query client never
injects remote bodies or full original response fixtures into the native
receiver. Test expectation is derived separately from original public
archive JSON and pinned official schema, not actual Blood output.

Historical old data only throughout. No claim that these fixtures achieve
current consensus/pruning adoption, full RPC compatibility, public peers,
current synchronization or production readiness.

## Measured native verification

All twelve actual local curl HTTP/2 gRPC connections passed in one private
network namespace. Actual upstream native producer PID2 and validated
archive peer PID3 exchanged the complete previous 459-event proof path
with exact raw producer/consumer equality. Each downstream receiver
independently received the same 146 actual messages (26 requests, 120
responses), exact official P2P protoc roundtrip and independent original
header/body order. The respective receiver and RPC service were the very
same native PID923 (forward) and PID1288 (inverse), not another fixture
server. 119 significant raw response/envelope payload/hex absence checks
on the requester executable and only local source inputs passed.

| Actual archived generation | RPC case | gRPC status | Responses |
|---|---|---:|---:|
| high320 | exact headers and selected-path batch | 0 | 10 |
| high320 | unknown archive hashes | 0 | 2 official errors |
| high320 | unsupported optional modes | 0 | 3 official errors |
| high320 | truncated message after valid one | 3 | 0 |
| high320 | duplicate request ID | 3 | 0 |
| high320 | submission refused | 12 | 0 |
| high320 | wrong generation route | 12 | 0 |
| high320 | standard current RPC route | 12 | 0 |
| inverse211 | exact headers and selected-path batch | 0 | 7 |
| inverse211 | former high generation route | 12 | 0 |
| inverse211 | malformed block hash | 3 | 0 |
| inverse211 | current DAG info refused | 12 | 0 |

All 22 returned protobuf envelopes equal the independently generated
official schema bytes, and actual responses are decoded/re-encoded by
pinned original protoc. The eight negative gRPC connections returned
zero application payload. All 108 high-generation and all 156
inverse-generation joint state/map/immutable files matched the
independent original physical oracle **before and after every query**,
plus the upstream prior 43 files throughout. High root
`7524f943ed2312e2395236e0b86ce33a59ba7b225a71650a554f0e2f6ea693c1` and joint
`d4a04720577cc1f6b1ce2fb847993d846576c5568ca5a4216ee63ea364a9baa7`;
inverse root `77a22f8a1310c90ef3133deaa228c9a40c5f3d8e32afa0acb6ce2620a39c0f38`
and joint `f208ed0d474ddf306c5d0e503257e0a5668dc93d27b52d1e74febef17e3898d7`.
Two package checks and lints passed (three inherited graph
manual_for_else advisories only; zero new lint). VM/native bounded
parser test 1/1 each, three external compiler private access refusals.
Native binaries from the final exact 396-file stage:
requester `c5ad790d741fbf850b40e4501217647a5a25c200122decbf21776ef4ace75af0`,
upstream reader `306e35b78e8933efa2f9fdc39e358ab9ea522572fb8e51c3ee3ca3a8542efc6c`.
The latter matched independent repeat compilation byte-for-byte.

Actual observed application response bytes and official schema projection
decodes are in `ACTUAL-DYNAMIC-JOINT-RPC.json` (SHA256
`dda4dc9bd476594a3928d133637c163ac5bfb16065c9097293bd4ee4ae61c023`).
`VERIFICATION.json` holds the actual per-connection statuses, process IDs,
request and response pins, exact physical checks, and final source pins.
No historical source rows are promoted to current authority.
