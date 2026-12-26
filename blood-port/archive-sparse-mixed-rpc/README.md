# Native sparse mixed archive read-only RPC (scope7)

A distinct archival-only query endpoint from the SAME actual native
Blood process which revalidates an interrupted sparse source, connects
to two isolated native archival peers, acquires the missing bodies,
validates original archive state, commits and reopens joint selected
chain / UTXO state. It never converts the mixed recorded+fresh receipt
into an old all-live scope6 proof or an acquired-current-state authority.
Prior modules remain unchanged. The overlay is exact staged source from
frozen archive-sparse-mixed-admission and
archive-dynamic-joint-rpc-lane-proof (including original accepted and
sequence receipt getters). All source dependencies are independently pinned.

**/blood.archive.v1.MixedChainArchive/MessageStream_<active_scope7_hex>**
uses pinned original official protowire.KaspadRequest/Response
protobuf for a bounded archival projection.
**/blood.archive.v1.MixedChainArchive/ReadStats_<active_scope7_hex>**
uses inspectable mixed_stats.proto: the original archived sink/chain,
exact retained and coverage counts, checkpoint UTXO root and sequence,
selected path and generation, **scope7 mixed proof and original content
identities separately**, recorded-source digest, fresh route pin and exact
source receipt, 11 recovered and 97 newly received original bodies,
and exact chain-source digest. The summary hash binds fields1..36 and
38..46, with domain KBMSTAT1. This is not a standard Kaspa RPC or a
claim of current virtual authority. Scope6 namespace/pins, normal current
route, stale schema, current subscriptions, malformed and duplicate
requests fail closed.

Read-only authority reopens the same actual scope7 joint pointer and
root-bound map before every connection and after every connection.
QView and its constructor and service remain private. The new
scope7 runtime rejects wrong-scope and wrong-generation preflights.
Official historical accepted-chain V1/V2, populated transaction lookup,
original complete body projection and KIP21 lane proof use the exact
prior native verified original History, including the explicit local-only
row319 companion. A received historical block is not a synced current
block. Absolute archival proof floor206 is not an adopted current
pruning point. This fixture is original Custom450 skip-PoW source
validation; current sync/admission/UTXO write/virtual authority all false.

## Reproduce

Requires pinned verified Blood0.0.22, LLVM19/Clang19, original pinned
protocol sources and official public archive fixtures from prior packages,
Python, protoc (or vtkprotoc-pv5.13), curl with HTTP/2, private user/net/PID
namespace and existing exact prior source packages. Run in this directory:

    python verify.py --blood /verified/blood --scratch /private/new --receipt /private/verification.json --capture /private/actual.json

The command stages immutable prior source packages, verifies exact
manifests, independently builds expected original responses, compiles and
tests actual Blood, and runs independent native h2c peers plus real curl
RPC connections under one isolated loopback network. Optional
--mixed-base, --rpc-base, --prior-roles, --prior-peers
paths accept only exact verified byte-identical earlier stage/source/roles.
The fixture does not use a prior withheld scope7 capture as input. The
raw new observed capture stays private; only the inspectable source and
sanitized verification receipt are distributed, with actual capture
SHA and byte count. No new opaque compressed or raw capture.

No public peers, no keys/signing/transactions sent to a network, no
nonce search, no funds, no current state writer. This is a finite
isolated archived research RPC server rather than a live node.

## Actual measured native verification

Two separate native archival producers exchanged exact459 application
frames each with two independent verified archive reader processes, both
same original historical high320 state. Two actual sparse seed processes
were SIGKILLed; the fresh successful restarted native PID3228 acquired
97 missing original bodies after re-authenticating 11 recorded bodies,
all108/216 transactions exact. The same PID then validated and committed
the scope7 joint203→422 state, reopened the exact physical pointer, and
served all14 independent real curl HTTP/2 connections. The new mixed
identity d4322927e65fdc604e55c520b8c5de4df3b66ff89529cd59fbce02168ccb5dc7
is not the original content identity. Scope7 joint generation
cad95d760fe5337a2ebe1ec9846407146367b6f112cdabb18b567835aeefba9c.
The independent physical oracle recomputed each original UTXO row and
root and both directions of the selected chain map from actual disk.
All108 joint files, both sparse record files and both peers'86
physical files were unchanged at every query.

21 exact response envelopes (including two custom provenance responses
and four typed historical authority refusals). Native source-derived
accepted chain responses: low211→high320 40 adds/147 accepted IDs;
fork256→320 removes5/adds30/108 accepted IDs; sibling319→320
removes1/adds1/4 accepted IDs. V2 FULL and reverse direct accepting-block
lookup each returned4 accepted records and3 authentic populated inputs.
Three complete body projections cover local211, explicit local319
companion and remote320. Five native KIP21 proofs, three inclusion and
two non-inclusion, independently decoded, root-verified and sequence
re-folded, plus two typed side/floor refusals. Eight refusal streams
returned zero replies. Exact custom stats high320: 422 UTXOs, 109
selected IDs, 215 selected accepted IDs, 321 original headers/bodies and
430 original body tx occurrences. The stale epoch and duplicate-address
cases never activate state or bind an RPC listener.

Fresh exact425 stage source files; Blood dynamic-receiver, integrated
and bridge check/lint pass (seven inherited nonsecurity advice;
no new findings), VM3/3 and native3/3 lane tests, five independent
external compiler privacy refusals. Native requester
8915ee6ab1772ccb9ae17cf05adff7062eb4b21fac4c2f44b20d0bdafb8f1151.
171 prior significant envelopes,130 on-demand envelopes and108
original body payloads absent from consumer/local prefix as required.
New private actual observed capture 2,240,522 bytes SHA256
8f891b59de42adc0887ecb63b9154d865bc403490276b2cf9aec8a76bfa21c79
withheld. Sanitized VERIFICATION.json is inspectable measured evidence,
not the new raw capture.
