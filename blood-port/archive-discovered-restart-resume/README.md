# Discovered native durable archival restart resume

This additive Blood 0.0.22 stage integrates the frozen recorded candidate
journal and process-restart receiver with the frozen canonical v10/v11
address exchange and bounded lab-only address selector. The sender is the
previous verified original public Custom450 Devnet skip-PoW archive reader;
there is no public peer, current consensus adoption, active state change,
wallet, mining, signing or broadcast. The dedicated lab identity and
fresh Ping/Pong exchanges are not cryptographic peer authentication.

The prior native archived seed and fresh process resume now each receive
the **discovery seed port only**, not the archive listener address. Their
actual addresses are learned independently on each process's new v10 or
v11 discovery connection using the pinned official default un-routed
RequestAddresses and Addresses wire, including responding with an empty
address list to the seed (no requester advertisement). A fresh local-only
manager reports the exact received response pin and selects the discovered
literal 127.0.0.1 archive endpoint for one actual archive connection.
The archive protocol remains v11. Both discovery proofs have distinct
actual process IDs, protocol and nonce, observed raw sender/receiver bytes,
and selected endpoint; they do not convey source, body, consensus or
UTXO authority. The pinned Rust production address manager skips loopback;
the deliberately restricted test manager is not production routing parity.

## Durable dependency and authority separation

The first process takes only the independently verified original local
source through row211 and configured genesis. After discovery and the
separate actual archived peer handshake it records actual application
observations directly in the frozen journal. The existing interrupted
mid-batch path yields exact 37 recorded observations, 11 checked bodies and
22 transactions. Generation, object, route, report/transcript and source
pins and the prior archive challenge are still bound by the existing
188-byte immutable anchor. The exact frozen independent journal oracle
fixes original physical 38 files. A new process can only reopen that
exact independently expected digest and independently expected anchor.

Fresh resume checks both pins, local proof, and the full saved candidate
before opening even the discovery socket. It then performs a separate
actual address exchange; the earlier address information is not a
sufficient or persisted authorization to dial a new archive peer.
The new archive handshake must use a fresh challenge and route; the
complete selected/score locator and canonical header graph are received,
compared and all cached bodies are requalified before only the remaining
97 missing original bodies are requested. A positive result is the
distinct mixed ResumedEvidence, not the all-live Acquired type. Disk and
address metadata are explicitly not live-receive or consensus proofs.

The verified prefix and mixed receipt preserve the previous 108/216
body/transaction graph and hash commitments; original nonancestor row319
still lies outside this structural acquisition. No current or archival
state apply is issued. The original recorded journal remains byte-for-byte
unchanged through fresh resume or refusal; the new 97 received candidate
bytes are not written into it. Each resumed process makes at most one
archive attempt after the one recorded prior attempt. External callers
could initiate a new separately authorized resume from the same independently
pinned evidence; no persistent global retry counter or multiple-writer lock
is claimed. This is the previously separated archive evidence scope.

## Source and runtime

The new stage is additive; the two previous source packages and their
receipts are pinned and unchanged. The previous independent 38-file physical
oracle and prior reconnect wire oracle are reused exactly. The external
discovery oracle encodes actual observed local port responses with pinned
official protoc, not prerecorded fixture bytes supplied to either native
requester. The native prior archive producer and verified archive reader
roles are reused only when their binary digests match the frozen receipt.
The new native combined requester and longer dedicated discovery seed
server bind only within the isolated Linux user/PID/network namespace.
The verified archive reader first completes all 459 upstream original
archived messages and existing depth/virtual/store verification.

Use test.sh with BLOOD absolute pinned compiler path, LLVM19 native
toolchain and a fresh private scratch location. The script builds all roles
from pinned source, checks VM/native and both prior external privacy/type
gates, verifies no embedded original remote envelopes and performs actual
loopback-only tests. The pinned VM's 64MiB large-address stress allocation
limit is separately reported; the full 2500/2501 native test must pass.
The prior exact compiled archive sender/producer can be reused when their
frozen digests match (as in the verified run), not a new unverified engine.
The raw measured receipt is stored compressed as repository-safe base64
text and may be independently reconstructed using materialize.py.

## Actual verified results

All four native two-process archived cases passed, using eight distinct
actual address-discovery streams and eight separate actual archived v11
connections. Every initial process selected the address learned via v10
discovery; every new resume process requalified the exact original recorded
journal and then learned the address again via new v11 discovery. The actual
discovery seed PID493 advertised only the verified localhost archive
listener; requester did not advertise an address.

The positive initial PID494 discovered the endpoint with nonce750, then
the existing archived nonce594. It persisted the independently verified
37-observation/11-body prefix and was SIGKILLed after stable commit.
New PID540 re-opened the exact unchanged journal/anchor before discovery,
learned the endpoint again with nonce751, and established the new archived
nonce595, fresh route and exact header-graph match. Only 97 new original
bodies were fetched; the result was explicitly mixed 11 recorded +97 fresh,
108 bodies/216 transactions, never Acquired or any current authority.
The two independent discovery receipts each bind the actual response pin
901f66b4b8b5ffc5febeac662771a12be22a0e26652651ff40e9001d8c5c00c5
at the observed runtime endpoint (not an input pin).

Stale archived route, duplicate cached body and second interruption each
refused to produce mixed acquisition. Four independent local stale/corrupt/
forged journal or anchor probes refused *before even a discovery handshake*.
Nine further actual discovery exchanges (bad IP length, duplicate, forbidden
documentation IPv4, port overflow, mapped IPv6, privileged port, empty,
wrong response route, and over-16 cap) were executed from independently
validated exact recorded-prefix copies; every one refused before archive
dial. All 38 candidate files and 43 archive-reader files stayed byte-for-byte
identical in every case. No external route or public interface was present.

Total: **17 actual discovery streams**, 8 v10/9 v11, 8 actual archive
connections, four separate-process restart cases, four pre-discovery
provenance refusals, nine actual discovery-policy refusals. Exact sender/
requester raw bytes checked against official protoc for both protocols
and both independently learned endpoint phases. Native 7/7, VM 6/7
(one known full 2500-entry stress refused by fixed 64 MiB VM allocation
budget; native passed); all seven compiler privacy/type probes refused.
Both new native roles and unchanged original roles verified absent the
171 prior significant upstream response envelopes, 130 archived reconnect
response envelopes and 108 complete original BlockMessage payloads.
