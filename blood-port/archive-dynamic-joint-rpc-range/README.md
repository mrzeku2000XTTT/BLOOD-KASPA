# Scoped historical GetBlocks pagination

Distinct additive native extension after the full-body archive RPC
projection. Uses exact same original scope6 native dynamic acquisition
and typed archive state/selected-chain joint manifest. No previous
source package changed, no state writer change, no duplicate full5000
replay. The same native process that discovers the original selected DAG
range, receives108 actual original remote blocks, verifies complete
bounded original archive after joining independently verified local
prefix211 and local-only sibling319, and durably publishes its scope6
joint state then serves explicit historical GetBlocks queries.

Same private generation-pinned archival h2c gRPC method as previous:

`/blood.archive.v1.ChainArchive/MessageStream_<64 lowercase joint hash>`

Official pinned protobuf KaspadRequest/GetBlocksRequestMessage (1031) and
KaspadResponse/GetBlocksResponseMessage (1032). No current official
`/protowire.RPC/MessageStream` service, no live peers, current-sync,
pruning/adoption, current chain authority, current balances,
timestamp/nonce validity, or current virtual acceptance. Historic
skip-PoW archive only.

## Bounded coverage and ordered pages

Active high joint generation row320 provides exactly the original
prefix0..320; inverse active row211 provides prefix0..211. Although
explicit single GetBlock lookup may retain earlier-known later history,
**GetBlocks low must belong to the active prefix**, therefore the inverse
rejects row320 as a range anchor. Only fully sealed original source,
not unverified headers or caller-supplied rows, can open the archive
range. Reopen active physical joint map/root before and after connection;
physical forward/reverse selected indexes checked against original
selected-parent path. Independently reconstruct complete inclusive DAG
reachability from exact original ordered direct parents and re-hash
headers; original consensus-ordered mergesets are selected parent
first then ascending blue work/raw hash. Cross-check sealed source
merges where available, plus independent original context oracle all
320 non-genesis source rows.

Original Rust `get_blocks_call` behavior as mapped in
[RUST-MAPPING.md](RUST-MAPPING.md): missing or explicitly empty lowHash
defaults to original genesis; low inclusive; includeTransactions
requires includeBlocks; otherwise exact typed official invalid-flags
error. Common selected-chain ancestor even for nonselected known low.
Original mergeset size limit64 means effective loop budget65,
**unfiltered** current whole merge set size checked before original
low inclusive DAG past filtering. Never divide a merge set to fit a
page. Include highest selected-chain block reached once; low inclusive.
When reaching the active archival tip, append the bounded coverage
anticone filtered against low and existing list only. Nonterminal pages
never append the anticone. The original whole-merge budget allows actual
response page length66 or67 with inclusive low and endpoint; the method
does not replace this with a guessed max-count or offset.

Important scope distinction: actual Rust current get_anticone uses its
current virtual parents, which this project **does not have**. This
archive intentionally uses all explicitly known terminal tips of the
complete active original prefix (sink first then deterministic descending
blue work/raw hash) as the ordered BFS coverage input. Bounded original
prefix tips high=[320,319] and inverse=[211,209,210,208,207]. The exact
original BFS algorithm stops when reaching sink past, filters any sink
future, and returns deduped terminal coverage anticone. This is a complete
historical original-prefix coverage contract, not current virtual-parent
selection, current virtual UTXO, or a claim about current peers. Proof
validates the selected sink, row count, all known terminal coverage
and active state marker before opening the query socket; readiness
explicitly labels currentVirtualAuthority=false.

Expected full pagination from default genesis, using **the actual
last returned selected hash** as next inclusive low until the known
active sink is reached (the terminal page may append non-selected
coverage after the sink; do not continue from that terminal anticone):

| Archive active tip | Inclusive page low → highest reached | Response count |
|---|---|---:|
| 320 | 0→66, 66→134, 134→197, 197→261, 261→320 | 66,67,66,66,60 |
| 211 inverse | 0→66, 66→134, 134→197, 197→211 | 66,67,66,16 |

Complete active coverage exactly321 and212 unique original hashes
respectively after dropping only the one inclusive repeated low per
next page. High terminal coverage anticone=[319], inverse terminal
coverage=[209,210,208,207]. Nonselected low319→320 returns original
ordered [319,318,320], with low not duplicated by terminal anticone;
low320→320 returns [320,319]. Nonselected low207→211 returns original
ordered [207,206,205,211,209,210,208] under inverse, including each
remaining known archival terminal coverage vertex once. Explicit
historical row319 never falsely claimed to be a selected or remotely
acquired block. Unknown hashes return official-format archival RPCError.

Exact ordered response blockHashes, optional corresponding blocks
(header projection or complete original available non-verbose consensus
transaction fields) share previous exact verified body projection and
must match original source body Merkle/IDs/full hashes. No preloaded
expected response payload, no invented block/tx verbose/status fields
or current confirmations. Requested body unavailable, corrupt or mismatched
fail closed before projection; whole page atomic response, strict
message and aggregate bounds. Invalid request after valid buffered
request returns zero application payload. Scope-specific wrong
generation or normal current RPC path explicitly refused. No user-added
transaction or state mutation.

## Reproduce

Blood0.0.22, pinned LLVM/Clang19, original public source archive,
official pinned schema/protoc or vtkprotoc-pv5.13, curl HTTP/2 and
private user/network/PID namespace. The verifier prepares prior frozen
scope6 stages or accepts the exact prior full-body stage --base.
Build native range receiver and unchanged prior original sender.
Optional prior exact original reader/producer/input reuse uses pinned
hashes, does not skip actual live isolated transport. Actual independent
harness reconstructs every non-first-page request from its previous
actual official decoded response, compares each entire protobuf
response to independent original source oracle and checks every physical
file around each query. See RANGE-ORACLE.json for exact ordered rows
and original hashes, RUST-MAPPING.md for precise original paths.

```sh
python verify.py --blood /verified/blood --scratch /private/new \
 --receipt /private/verification.json --capture /private/actual.json
```

## Actual measured native verification

One actual upstream original proof/retained depth/virtual/state reader
process (PID37) consumed the 459 actual archived protocol messages, and
two independent downstream dynamic Blood processes (high PID957 and
inverse PID1283) each derived their exact actual original 146-message
acquisition (26 actual requests, 120 actual replies) with exact pinned
official P2P protobuf roundtrip. The respective downstream requester
was itself the actual scope6 validated read-only GetBlocks server PID.
No synthetic network-response substitution. 119 significant original
remote-response raw/hex/payload absence checks in consumer executable
and local-only inputs passed.

All19 actual external curl h2c archival RPC connections, all16 entire
official protobuf response envelopes independently exact:
13 positive range responses and three precise typed RPC errors
(unknown hash, upstream invalid options, retained original hash outside
active inverse coverage). Five gRPC failure connections returned zero
application payload, including malformed-after-valid, incorrect generation,
former high generation after inverse, and standard current route.

Nine total actual page responses with seven continuation requests
reconstructed from the prior *actual observed decoded* last selected
hash. Both generation coverage sets exactly match all original rows
in their active prefix: 321 and212 unique ordered coverage hashes
respectively. Actual page lengths and terminal coverage tails exactly
match tables above. No anticone on interrupted pages, inclusive low
appears only once per page; terminal anticone deduplicated against
low, as demonstrated with non-selected low319 and low207.

Mixed page/extra lookup projections: 219 total original RpcBlock
projections, including145 complete body projections (208 original
transaction projections) and74 header-only projections, exact
independent official protobuf bytes. These mixed range tests are not
a duplicate of the earlier complete single GetBlock corpus and do not
claim full current verbose data. Each query also checked exact original
physical state/selected-chain oracle: all108 high files, all156 inverse
files and all43 prior upstream files unchanged. Verified high root
`7524f943ed2312e2395236e0b86ce33a59ba7b225a71650a554f0e2f6ea693c1`,
inverse root
`77a22f8a1310c90ef3133deaa228c9a40c5f3d8e32afa0acb6ce2620a39c0f38`.

Final exact399 staged source files; two package checks and lints
clean (only three inherited original graph search advisories), VM/native
request parser tests 1/1 each and three external compiler refusals.
Native requester
`ef783ae56f268e138b7d582c9c694150fe38c6594bcabf4fd58c18f2f1982a79`,
prior unchanged upstream reader release reused
`306e35b78e8933efa2f9fdc39e358ab9ea522572fb8e51c3ee3ca3a8542efc6c`.
Independent source oracle cross-checks all320 original non-genesis
ordered mergesets/selected parents against previous verified contexts.

## Source-only publication evidence

The private actual observed capture was 1,757,917 bytes, SHA256
`6d2f501bb60ae2d019a39d8fa278fcc0a4f976e02308006d444ca2b0f88e66d0`.
Neither its raw bytes nor opaque compressed encoding is distributed in
this source-only package. The inspectable independent original-source
oracle, exact verified source/staged manifests, actual per-case counts
and hashes, and reproducible native test harness remain included.
Reproduce locally from pinned public original source fixtures with the
command above. The output capture and receipt paths are private local
paths for inspection; the source-only package does not require a
previous observed capture from this implementation. The native stage,
production code, and actual verification harness are unchanged.

A captured result cannot mint native live acquisition or
active consensus authority. This remains proof-backed historical
diagnostics and not a current node GetBlocks view.
