# Durable two-endpoint native archive failover (source-only)

Blood 0.0.22 laboratory only. This joins previously verified real isolated
peer A/B failover and durable recorded-prefix process restart. The initial
requester gets only a discovery seed port and independently authenticated
original local211 data. It does not receive either archive endpoint or any
expected remote response payload. All listeners are literal 127.0.0.1 inside
an explicit isolated Linux user/PID/network namespace; no public peers.

Each independently launched archive peer reconstructs and verifies the
original 459 proof/trusted/UTXO/SMT/ordinary envelopes using the existing
complete contextual depth, virtual and durable archival state path. Both
are the same authentic original historic Custom450 Devnet **skip-PoW**
archive root/high320. They are not a current synchronized node. A's prior
actual failed response can retain 11 structurally verified bodies; B's fresh
qualification is mandatory and must independently match complete candidate
ancestry before the old recorded prefix is reused.

## Durable authority boundary

The exact existing 37-event recorded prefix, original configured local
source, prior graph, transaction/body commitments, route803 and pending
state are sealed in the existing candidate journal. A separate immutable
`KBDRFA01` retirement anchor embeds the exact existing 188-byte `KBDRES01`
anchor plus prior discovery seed/protocol, observed selected port, dedicated
lab identity, discovery nonce and exact canonical discovery response. Outer
SHA256 and externally retained expected SHA are required. On recovery the
original inner anchor is independently regenerated from the exact sealed
journal and the prior address response is decoded using the original strict
lab manager. Deterministic first selection must equal the claimed retired
endpoint; the initial lab identity must match the actual first role. This
binds historical metadata to the persisted original attempt, not a
cryptographic identity or network consensus proof. A caller choosing its own
entire alternate expected digest is not a trusted history oracle.

Fresh native process validates the previous journal and separate anchor
before any socket, authenticates another actual seed metadata exchange, must
observe a different seed challenge, restores the explicitly retired first
local endpoint in the metadata-only manager and chooses a different entry
from the fresh response. Actual archive B must negotiate the original network,
fresh distinct Ping/Pong, registered dedicated lab identity distinct from A,
and matching complete selected/score/header graph, with route sequence starting
from804. The exact previously checked bodies are revalidated and only missing
97 requested. The final `ResumedEvidence` remains mixed recorded/new evidence,
**not** all-live `Acquired`, state application or current adoption. Neither
newly received bodies nor attempt count are persisted by this bounded resume.
The 38-file prior prefix (37 original candidate files + retirement anchor) is
reopened and compared unchanged. No generalized multiwriter lock or indefinite
retry is claimed. This lab assumes the same validated seed supplies the two
candidate endpoints again and only two independently scoped archive roles.

Negative controls include stale range, wrong network, duplicate identity,
wrong independently expected generation/anchor, corrupt candidate object,
self-consistently rehashed false old route and retirement endpoint/identity,
and duplicate actual rediscovery. The stale B locator high316 is a genuine
retained prior block from the same verified original history, not a claimed
conflicting current chain. It must refuse before score/header/body requests.

The original schema and selected/score/relay flow references are pinned via
source-only `archive-peer-failover-source-only` and prior recorded journal
modules. Relevant Rust reference paths: `protocol/p2p/proto/{messages,p2p}.proto`,
`protocol/flows/src/v10/address.rs`, `protocol/flows/src/ibd/negotiate.rs`,
`protocol/flows/src/v10/request_ibd_chain_block_locator.rs`,
`protocol/flows/src/v10/blockrelay/flow.rs`, and
`components/addressmanager/src/lib.rs`. Rust production address management
excludes loopback; this lab does the opposite intentionally, and the durable
retirement/registry composition is Blood-specific, not full Rust parity.

## Reproduction

`test.sh` builds exact staged Blood source, checks/lints/native+VM tests,
compile-time privacy probes, independent archive/physical/absence oracles,
and launches the actual native isolated roles. Supply pinned compiler
absolute `BLOOD` and pinned LLVM19 runtime; script requires fresh scratch
and Linux isolated namespace capabilities. The unchanged original archive
producer/reader can be reused only when exact checked source/binary pins
match; the full script builds them from source. The independent source-only
prior failover package has no withheld capture dependency. The original
archival fixtures come from the pinned publicly available archive source.
No compiled executables, private state files, raw or compressed actual
new failover capture are published. A prior local report and SHA-256 cannot
by themselves reverify historical actual wire observations; rerunning the
native script independently generates and verifies new local captures.

## Actual verified source-only milestone

Two separately launched original archive peers (A PID35, B PID496) each
received and independently verified the original 459 upstream envelopes,
original identical archive identity `de3ac3085990084ee893028a8a03fa568cb4cc876ea64dd8ad937c07553d4778`,
root `7524f943ed2312e2395236e0b86ce33a59ba7b225a71650a554f0e2f6ea693c1`,
proof generation and 422-state physical root. Exactly eight proof and 35
state files on each peer were identical and unchanged (86 total).

All four first requester processes were truly SIGKILLed after verifying the
37-event prior journal and independent exact retirement anchor. All four
fresh requester processes were distinct and negotiated newly observed seed
and archive challenges. Each independently regenerated 38-file directory
was preserved without change. The exact prior journal generation is
`00ba539a54226682dc9251cbfc81ff505c4599688c5609703fabb99dbcc76940`.
The outer retirement anchor is 290 bytes for this original two-address
response, and its expected independent digest was checked in every case.

| Actual case | A PID → fresh B requester PID | A requests/replies | B requests/replies | Result |
|---|---|---:|---:|---|
| Full | 957 → 1005 | 14/23 | 25/109 | 11 recorded + 97 received, exact108 bodies/216 tx, 15 batches; mixed evidence only |
| Wrong network | 1144 → 1186 | 14/23 | 0/0 | B rejected before Pong/registration; no new bodies |
| Duplicate identity | 1191 → 1233 | 14/23 | 0/0 | Fresh Pong, old A lab identity refused; no new bodies |
| Stale original range | 1238 → 1280 | 14/23 | 4/4 | Authentic shorter high316 locator, mismatch before score/header/body; no new bodies |

Nine actual discovery streams (four v10 initial, five v11 fresh including
duplicate address), eight actual archive connections, four actual SIGKILLs;
actual request/reply application bytes matched independent protobuf oracle
and both separate native role logs. No raw handshake Version packet capture
is asserted. Six fresh local wrong/corrupt/forged processes refused before
any discovery/archive dial and preserved their respective38-file inputs:
wrong journal pin, wrong anchor pin, corrupt object, rehashed wrong nested
route, rehashed wrong retired endpoint and rehashed wrong first lab identity.
A ninth actual metadata exchange from valid cold recorded prefix returned a
duplicate address and was rejected without archive dial; all38 unchanged.

Exact reused original producer and archive reader checksum-identical to the
prior verified source-only experiment; all non-requester staged source files
byte-identical. New changed requester/discovery native binaries passed checks,
native9/9; VM8/9 with one already documented64MiB official-address boundary
refusal (native passed); six external privacy/type probes passed. Binaries
and inputs checked absent171 significant prior upstream envelopes,130
on-demand response envelopes and108 full original remote body payloads.

The private local observed capture SHA-256 is
`6786addbb47dcefd736782d0a3bbd702e3316c197de20d230c750a62f619a642`.
It is not included in this package. `VERIFICATION.json` records the prior
actual run and hashes; the standalone reproducibility path is to execute
`test.sh` against the pinned public sources and compare newly generated
native actual sender/receiver receipts, physical state and oracle checks.
No current/public authority, no all-live restart claim, no current state
application, no real wallet or funds.
