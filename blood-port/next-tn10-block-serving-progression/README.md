# TN10 archive-only relay block and block locator serving progression
Official v2.3.0 source pin 2607c4629fe3eddad4e957247c6955358fc96e04.
Native Blood constructs offline response plans; no peer connection or
live service. Distinct from client-side receiver, actual genesis-only
loopback service, current consensus validation and historical storage.

Actual HandleRelayBlockRequests obtains each requested hash's full block
with async_get_block, enqueues Block (field2) with exact request id as
response id, and stops immediately on get_block error. No special
NotFound reply. Empty list emits nothing, order and repeated hashes
preserved, response route copied including zero. Actual get_block
requires status.has_block_body, a header and transactions; archived
body availability here is evidence in a sealed historical projection,
not any current status. A known projected header without body stops
at ArchiveBodyUnavailable; absent projected hash stops at ArchiveUnknown.
Model successful prior records as a prefix and record the first missing
ID, without building later responses. All records are inert diagnostic
bytes; no socket/send authority. Startup sink advertisement is separate
and not instantiated by this planner.

RequestBlockLocator field46 route correlation: upstream checks existence
then derives from actual pruning point using selected-parent blue score
and exponential step distances. Here an immutable diagnostic archive
low (row161) is **not the actual pruning point**. Each included chain
step requires exactly one canonical direct parent in the archived
projection and strictly increasing claimed blue score. No unobserved
multi-parent selected-parent inference. Existing peer-sync build_locator
is reused for exact lowest ancestor at/above target and doubling step;
zero limit follows upstream Some(0) semantics (never equals nonempty
length). Header with intentionally omitted body may still form locator
history. Outside-span or absent high fails closed separately; the
archive-only refusal does not authenticate actual ancestry absence.

## Immutable evidence
Source-pinned genuine archive headers 161–172 plus sibling176 and
unrelated observed row85, 14 canonical historical hashes. Five exact
full historical body payloads 162,164,172,176,85 independently verified
from the prior signed transaction archive against header Merkle roots.
Nine other bodies deliberately omitted from this narrow diagnostic
projection; they are not claimed missing from current Kaspa. Exact
expected manifest digest KBLBSP01 binds source archive SHA, body archive
SHA, row order, raw header bytes and optional full block protobuf bytes.
Projection SHA dfd690686afb1a922c5963a993e6f3dacabc928058ea54e173dd3a676922f1f8.
Caller cannot select arbitrary digest, new archive low or mutate rows.
Blood re-decodes and verifies header canonical hash/full block header
and Merkle root before opaque Archive opens. This is canonical content
and conditional chain evidence, not full consensus / PoW revalidation
or any current pruning/selected-state authentication.

Request canonical envelope, only fields10/46, no response route in
request, 8 KiB bounded input, 128 local relay rows, 2 MiB bounded
catalogue/response, request id carried to response. The upstream relay
loop does not itself impose this narrow 128-row diagnostic cap. Errors
return no plan on malformed, unsupported, source, route or budget.
No provenance or status is asserted beyond this fixed projection; all
actual block-status, pruning, consensus, serve, admission, broadcast and
sync authorization flags false.

## Verification
Compiled actual original Rust HandleRelayBlockRequests loop,
Consensus.get_block, BlockStatus.has_block_body, SyncManager locator
and traversal lowest-chain method using typed stateless stores and
archive projection labels. 18 events: nine actual locator cases and
nine relay/status cases (including synthetic invalid/pending/missing
transactions conditional status tests, no actual status claims).
Control tests confirm exact sequence, duplicate, empty, zero route,
known block outside span, first-unavailable termination, and sibling
branches. Original macro route and wrapper source pins retained.
Independent pinned protoc generates 67 byte-exact header/body/request/
reply vectors from 14 canonical archive header records and five full
bodies. Native reconstructs exact corresponding outer replies, uses
already canonical pinned full BlockMessage payload; no arbitrary general
block serializer claim.

8/8 actual Blood VM, 8/8 optimized native, clean check/lint, two expected
external private Archive/Plan literal compiler denials. 102 staged source
pins. vectors.py verifies original Git blobs, exact earlier archive
body oracle and body source; run with restored BLOOD_RESTORED_PORT_ROOT,
Rust1.95.0, exact reference and protoc, --write generate (omit --write
verify). stage.py creates isolated source workspace; Blood 0.0.22 offline
blood check/lint/test blockserving, VM -k pure and native --release,
--timeout 180. forge-denial.blood.txt temporarily copied into staged
package only for expected refusal. No network, signer, wallet or mining.
