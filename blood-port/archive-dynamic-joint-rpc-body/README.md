# Native archive full-body GetBlock RPC projection

Additive, source-only to the previous exact `archive-dynamic-joint-rpc`
scope6 proof and historical query implementation. No edits to prior
packages or active physical state format. The same native process
actually discovers the historical DAG, receives the 108 original remote
bodies, joins the independently verified local 211-row prefix and
separate local-only original row319, fully verifies original bounded
archive and publishes its scope6 joint typed UTXO / selected-chain table.
Only then can it serve the private **archive-only** official protobuf
projections. No recorded remote body injection or current peer/node
adoption, skip-PoW archive only.

The generation-pinned historical method
`/blood.archive.v1.ChainArchive/MessageStream_<64 hex joint generation>`
continues to refuse the ordinary current `/protowire.RPC/MessageStream`
path, a wrong/stale generation, submits, unrelated operations, malformed
and duplicate request IDs. Read-only queries have no external state
writer; full active physical state and joint map are independently
reopened/reverified around every connection. No concurrent external
writer supported. The existing header-only and selected-chain
projections are preserved exactly.

## Exact original body projection

`GetBlockRequest.includeTransactions=true` now returns all original
available `RpcBlock.transactions` in original order. The actual
`kaspa.peerblockbody.decode_body` reconstructs immutable original typed
transactions from the already-sealed `ArchiveProof` history; each canonical
preimage, full hash, transaction ID and root must match the original
proof's records and canonical header re-hash before conversion. Missing
body returns explicit official RPCError, unrecognized body capability
refuses, incorrect body identity or roots fail closed; no header-only
fallback presented as a complete block. Before binding either live
local RPC socket, verify the actual active original body and reject
its removed body, corrupted body, and different authentic original
genesis body using the identical body gate. The complete archived
fixture has no known header-only row, so that missing-body test is a
direct removed-body gate test on an actual sealed block, not a false
claim to receive real header-only data from a peer.

Exact pinned original v2.3.0 grpc/core/src/convert/tx.rs **non-verbose
consensus fields**: version, input previous outpoint, opaque original
signature script, sequence, sigop count or compute budget, outputs
amount, script version/script, lock time, subnetwork ID, gas, payload,
and storage mass. Omit proto3 empty strings/scalar zeros exactly;
preserve required nested outpoint/script key messages. The original
archive has 110 version0 and 320 version1 transactions, all non-covenant,
zero storage mass, zero compute budget. Two additional deliberately
non-spendable synthetic structural codec vectors prove nonzero storage
mass and both version0 sigop/version1 budget fields, scripts, quantities
and payload against independently encoded official schema. No actual
nonzero mass/budget archive claim on this bounded range. Existing body
decoder refuses unsupported transaction versions/covenants; no current
covenant consensus support claimed by this route.

This is the exact original header + complete **non-verbose** transaction
projection in official protobuf KaspadResponse format, not full current
Rust getBlock RPC behavior. The original official Rust current service also
populates optional block/transaction verbose/address/current-status fields;
this route deliberately omits them instead of inventing contextual current
values. Original timestamp/nonce/public historical signatures are exact
stored evidence only, not proof of live PoW/timestamp validity, custody,
new transaction signatures, spendability, mining or submission.

Independent Python original-source oracle rederives all 321 actual
original header body Merkle roots from the 430 canonical preimages and
their domain-separated full hashes, and checks every expected RPC
projection using original pinned Kaspa schema/protoc. Explicit original
provenance: 212 locally verified rows (including original genesis), 108
actual remote received original full blocks (216 transactions), and one
independently local-only sibling row319 (2 transactions). Querying a
historical sibling does not promote it onto the selected chain, even
after the archive inverse. Actual RPC clients never supply any body data
to the receiver. All 321 bodies are queried in independent bounded
batches of at most16 at high320; inverse then repeats three historical
body projections under the distinct lower joint-generation manifest.

## Reproduce

Blood 0.0.22, pinned native LLVM/Clang19, original public archival source,
Python, official pinned protoc (or vtkprotoc-pv5.13), curl with HTTP/2,
isolated user/network/PID namespace. Prior exact frozen original source
stage is generated automatically, or supplied by `--base`. Optional
prior role/input and unchanged upstream reader binary reuse requires
exact previous pinned binaries. Fresh private scratch, no external
network or public current RPC.

```sh
python verify.py --blood /verified/blood --scratch /private/new  --receipt /private/verification.json --capture /private/actual.json
```

The independent test-only synthetic vectors are regenerated by
`synthetic_oracle.py --check`; original-source full body manifest by
`rpc_oracle.py --check`. Neither synthetic vector nor original expected
RPC bodies are fed to the release native receiver, which constructs
every response from its own actual live acquired and locally validated
history. The actual test verifies all source/physical pins, no mutated
joint or upstream files during queries, external compiler privacy of body
projection issuer, complete official protobuf roundtrip, and immutable
generation-specific route refusal.

## Measured actual native verification

Actual isolated original upstream proof/retained depth/virtual/state
reader exchange: 459 application records, exact raw producer/receiver
parity. Each of two actual native dynamic receivers then received 146
original on-demand records (26 outgoing and 120 incoming), exact
original pinned P2P protobuf roundtrip, independently verified original
scope6 proof with local companion only after transport completion, and
the active original body pass/missing/corrupt/wrong-body refusal before
socket. Native query service same process IDs: high PID924, inverse
PID2597. Both actual receipt histories match previous observed original
peer sequence; 119 raw significant response/envelope/payload/hex absence
checks in native consumer and its local-only inputs.

Actual 33 independent curl h2c gRPC connections, exact 343 official
protobuf response messages:

- 21 high-generation body batches all321 distinct original bodies and
  430 transactions, exact original ordered consensus fields and
  independently rederived body Merkle commitments;
- inverse low-generation 3 additional complete projections (5 txs)
  including separately retained original nonancestor row319 and
  previously high320; all 69 selected IDs still match low archive;
- 5 header-only and 9 historical selected-path responses unchanged;
- 5 exact typed official RPCError responses; 8 malformed/duplicate/
  wrong-generation/unsupported/current-path gRPC refusals, all zero
  application payload. All response bytes match independent original
  protoc encoding and actual decoded/re-encoded official schema.
- Before/after every connection, exact independent physical oracle
  equality: all108 high and156 inverse scope6 joint immutable/pointer
  files and all43 upstream prior files unchanged. Active high root
  `7524f943ed2312e2395236e0b86ce33a59ba7b225a71650a554f0e2f6ea693c1`
  and low inverse root
  `77a22f8a1310c90ef3133deaa228c9a40c5f3d8e32afa0acb6ce2620a39c0f38`.
- Final exact 398-file staged source, two checks/lints pass (only three
  inherited graph search advisories), VM and native 3/3 tests, three
  external private projection/compiler refusals. Native requester
  `6c693c9de0d2636ead84d2d85f05a43427fd0dcc1e53a545186dfece9fddb5d5`.
  Prior untouched reader exact release reused
  `306e35b78e8933efa2f9fdc39e358ab9ea522572fb8e51c3ee3ca3a8542efc6c`
  (its complete staged package and dependencies unchanged).

Actual raw captured JSON (including actual response hex/official schema
decodes) is 2,443,079 bytes, SHA256
`13a8419938beeb853309f0628c3ca56588271d94c6aa22d3843655e4d0f51ecf`.
To keep source review efficient, its exact immutable bytes are stored
as ASCII base64/zlib in `ACTUAL-DYNAMIC-JOINT-BODY-RPC.json.zlib.b64`.
`CAPTURE-ENCODING.json` commits the encoded/compressed/raw byte lengths
and hashes. Check or decode losslessly into a new private file:

```sh
python materialize_capture.py --check
python materialize_capture.py --out /private/actual-observed.json
```

This decoder is evidence-only, not a means to issue live Acquired,
ArchiveProof, or replay authority. Only the isolated native acquisition
path can issue its original sealed live proof. Raw observed capture is
not embedded in the receiver/producer executable, not an input fixture
for the receiver, and not a current network chain.
