# Blood native scope6 archived sink and chain statistics

Additive staged-only source extension to the prior exact native
dynamic archival accepted-ID RPC. Same actual receiver, original
bounded archive proof and physical joint state/selected-chain map.
No new state writes, no public peer, no current virtual/retention
authority, no active mining or wallet path.

## Official field compatibility and explicit refusal

The existing private generation-pinned route
`/blood.archive.v1.ChainArchive/MessageStream_<joint_generation>`
now handles official GetSink (1012/1013) and GetSinkBlueScore
(1054/1055) messages with empty canonical payloads. Result is the
*archival* sink hash/blue score, verified by original canonical header,
selected history, re-opened physical marker and bounded complete
original DAG ranking. Normal current `/protowire.RPC/MessageStream`
is still refused. No current virtual/sync/notification statement.

Original Rust GetBlockCount (1033/1034) is **estimated** from virtual
DAA and retention-root DAA (not actual block or header inventory).
GetBlockDAGInfo (1035/1036) needs current virtual bits, PMT, DAA and
parents, pruning point and network profile. These aren't available
from bounded archive state, so both return an exact original official
typed RPCError, with no misleading zero/default stats or substituted
sink fields. The original estimate's arithmetic is ported privately
with saturation/max/fallback tests only. It cannot infer missing
virtual authority. Original Rust GetHeaders is unimplemented.

## Explicit archive stats schema

Actual separate generation-pinned route on same listener, not an
official current RPC:
`/blood.archive.v1.ChainArchive/ReadStats_<joint_generation>`.
See fully inspectable `archive_stats.proto`. Request includes exact
32-byte joint generation and unique nonzero request ID. Both path and
generation must match independently reopened verified view. Request
and reply are protobuf, canonical gRPC identity envelopes. Response
contains scope string, exact archive sink row/hash/DAA/blue/work/bits
and original header timestamp/declared pruning hash (not committed
current PMT/pruning), disk-verified UTXO root/state count, original
sequence/checkpoint/state/joint/path identity, exact physical selected
height and count including genesis, active bounded coverage header/
complete body/transaction occurrences, named retained original
inventory (which remains known after inverse), original complete
snapshot cache counts, exact selected-path accepted-ID occurrences
and original bounded coverage tips/anticone. Coverage tip hashes are
not current virtual parents. Body transaction occurrence count is
not selected-path accepted-ID occurrence count. False authority flags
are explicitly named in the proto schema; canonical proto3 default
false, true archive-only and skip-PoW. Summary pin = SHA256 tag
KBASTAT1 plus canonical protobuf fields1..36 (without request ID);
includes physical selected-path pin and exact scope/commitments.

Verified scope boundary is original skip-PoW archival proof. Archive
history holds all321 original headers and complete canonical bodies,
while active high320 covers321 bodies and430 body tx occurrences,
physical 109 selected IDs/height108,215 selected-past accepted ID
occurrences and422 UTXOs. Actual inverse211 covers212 bodies/212 body
tx occurrences, physical69 selected IDs/height68,68 selected-past
accepted IDs and203 UTXOs. Retained inventory remains321/430
independently original verified after inverse; no false current stats
or current/pruning/virtual authority. Original history keeps genesis
and original complete snapshots rows211..320 (111 full known
snapshots); active inverse coverage has two such snapshots. These are
in-memory sealed original source snapshot counts, not physical
database retained checkpoint count. Native body decode and acceptance
proofs are prior existing original validations, not RPC-supplied
caller data. Independent inspectable STATS-ORACLE.json calculates all
exact fields from original source, existing exact original acceptance
oracle, and independent physical generation oracle.

## Reproduce

Pinned Blood0.0.22 and native LLVM/Clang19, official original
public archive and schemas, Python, protoc or vtkprotoc-pv5.13,
curl h2c, private user/network/PID namespace.
No raw or opaque capture distributed. Native harness receives
actual original archived transport, builds same joint state,
and compares exact official/custom protobuf bytes from independent
source-derived oracle. Optional byte-identical previously built
reference producer/server roles and exact stage may be reused.

```sh
python verify.py --blood /verified/blood --scratch /private/new \
 --receipt /private/verification.json --capture /private/actual.json
```

See RUST-MAPPING.md and STATS-ORACLE.json. The independent scoped
stats oracle can rerun `python rpc_oracle.py --check`.

## Measured native verification

Actual isolated upstream P2P reference producer PID54 and native
state/reader PID55 exchanged all459 original proof/trusted/UTXO/SMT/
ordinary application frames, exact source commitments and depth/
virtual reference/physical state. Independent dynamic native
receivers consumed two actual identical146-frame on-demand exchanges,
26 requests and120 replies each, then verified original archive scope6
joint state. Actual query listener same native PID975 high320 and
PID1288 inverse211. Local original nonancestor row319 is exact
independent complement only after actual exchange; never remote.
119 original remote-response absence checks in native requester/local
input data. Normal protocol/current attempts deliberately fail closed.

All14 independent real curl h2c gRPC connections passed. Eight exact
official schema responses: four true historical sink/blue score
responses (blue319/207, DAA of archived sink318/206 is separately
labeled), four exact typed virtual-authority refusals for official
GetBlockCount/GetBlockDagInfo. Three exact custom scoped archive
statistics messages, each independently encoded/decoded and exact
byte-identical. Summary pins high
b3c4f37e11fb3ef123e6c9e7689656350d696f26b5a0d922578aa2ecfc8b05c2
and inverse
4959faec3e1ec8acc1a8544e751ca47146ac3f9d9f87cfaa86a91af3d9c8e258.
All10 negative streams passed with zero application bytes: current
official path, wrong/old generation routes, forged/old generation
body, wrong schema, malformed after valid, duplicate ID, original
unimplemented GetHeaders and current sync refusal. Each actual query
left all108 high or156 inverse physical state/map files and prior
43 upstream files byte-identical to independently verified storage
oracle. No current authority flags set.

Two native and two VM tests, original estimate saturation/fallback
and scoped stats parser, four external privacy denials, check and
lint both packages (three inherited graph advice, no new findings).
Fresh exact401-file stage matches compiled source. Native requester
2bad78eab58b6ff28e55d19ea6ea327b620a1d8451218b60893224368f79ca2e.

Source-only package contains no new opaque or raw capture. Actual
private raw verification output 467226 bytes SHA256
b2d73ce5f6ffb3c3c8a018ffd9a7f544323ba4906e50007887cd53b918b9fbd8
withheld. Inspect sanitized VERIFICATION.json for actual proof and
response hashes/counts and rerun from pinned original public source.
