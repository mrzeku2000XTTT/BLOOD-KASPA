# BK-IVY-RECONCILE-011 — conditional private peer arbitration tests

Source-only design; no test execution or runner. Main
`5036c0e29b1b31fb8f00dfae172b32993593041c`, ARCHITECT Git blob
`d71d80861a634d90cff6fe68f7baf60d66919582`, architect #163 comment
[8142531922](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/pull/163#issuecomment-8142531922).
These tests are restricted to the single proposed private arbitration
seam; they do not duplicate the native archive provider, current owner,
transport decoder, codec, header validation, storage or route0 recovery.
Actual shared authoritative generation/point/path/history/pending-task
owner and owned transport-incarnation handoff remain conditional.

## Original boundary and why a private model is needed

Rusty Kaspa v2.3.0 pin `2607c4629fe3eddad4e957247c6955358fc96e04`,
`protocol/flows/src/ibd/flow.rs` exact retained SHA
`c04e5ea78cb883f2b0b17ed9edf21a412efca6d161dfade41b7023001d0e7fc7`:

- Lines 497–575 distinguish first full pruning-point entry, ordered full
  trusted-body prefix, optional subsequent header-only suffix; full
  body after header-only is wrong. Header-only evidence cannot be
  promoted to a full trusted-body outcome. This is existing original
  flow behavior; don't duplicate its actual parser or ACK behavior.
- Lines 654–717 `sync_headers` validates header-only blocks, joins their
  jobs and rechecks selected-parent status before advancing. That is
  not trusted-body repair or durable body/task completion.
- Lines 917–963 read the original ordered `BodyMissingAnticone` list,
  use default route-zero `RequestBlockBodies`, receive ordered nonempty
  bodies, look up the *expected local* header and GHOSTDAG, join every
  trusted validation job, finally clear the whole list. Already
  body-present entries may be legitimate idempotent repair work. Do not
  infer that retransmitted bytes were freshly validated: original
  body-present statuses may take the idempotent return before validating
  incoming content, and known-invalid status is not body-present work. Do not
  derive missing task authority from a same-hash header, body status,
  header-stream ACK, wire payload or caller-supplied flag. The response
  body has no independently authoritative hash/attempt identifier; the
  existing owner binds it to the ordered local request and authentic
  header/GHOSTDAG context.
- Lines 965–1048 ordinary missing-body acquisition requests ordered
  DAG/status-derived hashes using the incoming route ID, separately
  validates ordinary full block bodies. Do not conflate that route
  with trusted route0 or turn a route ID into a unique batch/lease ID.

Existing archival route0 historical restore and native ordinary
receiver already implement their scoped codecs and transport limits.
Current-main exact source documentation anchors are
`blood-port/stable-trusted-catchup-codec/README.md` Git blob
`24a2c30fee1007f045935f93dad0f6c80ade0dc0`,
`blood-port/stable-trusted-catchup-owner-review/README.md` blob
`b0db9493f2b267c63c35b7e7a48c018d8bc4b58e`, and
`blood-port/ordinary-ibd-native-integration/README.md` blob
`f335409c3b776ffb2fc54895847c06838d94e5ab` (read at the exact main
commit above).
Their archival image/context is not the original physical nonversioned
ordered pending list (`BodyMissingAnticone` registry prefix 61/0x3d) or
an authenticated current task issuer. A retained/read-only route0 review
can recheck a historical image and positional list without proving
atomic same-generation storage, actual tasks, marker clear or current
authority. A pure private model can describe an intended lease and
recheck relation; only a future real private owner can issue it.

Route0 fallback/ordinary route ID identify an existing connection/flow,
not distinct retry epochs on the wire. A stale response within the same
route/incarnation may not be distinguishable from fresh bytes. A local
attempt number is not extra network authentication. Pending-task retry
requires actual source-owner requalification of generation, point,
selected path, history and exact pending roster and a fresh owned
transport incarnation (or a separately verified owner drain/retirement
proof). The model's conditional typed inputs/fixtures do not establish
that real handoff. No synthetic permit, peer wire stamp or caller flag.
Original current IBD singleton ownership is separate from these two
descriptive historical reader slots. Healthy-reader fixture independence
cannot establish simultaneous current IBD ownership or bypass that guard.

## Required seam-level expectations (planned, not results)

Use disjoint synthetic peer/lease/context labels only, with same-hash
header/body controls and typed absent context. Fixtures are not captured
block data, real graph generations, active network or authorization
tokens. Any exact source groups are defined beside the **one** proposed
private seam, no test-only public authority constructor or extra owner.

1. **Conditional binding refusal:** insufficient/unavailable owner or
   absent prerequisite refuses request without modifying either peer or
   pending roster. Conditional fixture matching can test private local
   decisions only; it cannot yield current/import/marker-clear permit.
2. **Header-only versus trusted action:** same requested hash in a
   header-only result cannot account for a full trusted-body obligation;
   the modeled full-body metadata inspection returns `MetadataOnly`,
   never consumes a response, advances a cursor or validates actual
   body bytes. Repeat inspection is descriptive, not duplicate progress.
   This is not a new parser, real task join or durable marker clear.
3. **Per-peer ownership and route scope:** wrong peer, wrong lease,
   wrong response route, ordinary vs trusted mismatch or out-of-order
   local response cannot advance or cancel another peer. Completion of
   one isolated fixture does not establish any other peer's ownership.
4. **Stale owner view:** mismatched generation (including same image or
   hash returned after advance), pruning point, selected path, history
   or pending roster refuses before consuming a response/retrying. A
   changed context with the same generation is insufficient. Retain
   local pending work; no actual storage mutation or marker clear.
5. **Cancellation:** only the exact owned current lease may be canceled
   (or delegated timeout observed); stale/foreign cancellation must
   leave a different live lease and healthy other peer unmodified.
   Keep pending work; cancel is not success. Retire/revalidate the old
   transport ownership before subsequent retry.
6. **Retry:** identical stale owner/ambiguous old incarnation is refused;
   newly requalified context and fresh owned incarnation, if matching the
   private seam's conditional model, may return a read-only
   `FreshOwnerLeaseRequired` preview, never install or return a new
   active lease. Lower epoch and equal epoch changed digest/point/path/
   history refuse. Greater epoch must freshly qualify the whole unchanged
   logical roster, kind and count, with matching separate pending metadata.
   Late old-lease responses/cancel and attempts to re-begin around
   retirement do not progress anything. Repeated preview cannot imply a
   real authenticated source, owner grant or network delivery.
7. **Healthy independence / terminal:** cancellation, stale response,
   refusal and retry for the first peer preserve the second peer's full
   descriptive active/retired lease and incarnation tuple. Healthy peer
   can continue its own conditional metadata inspection. Attempt identity
   exhaustion refuses before wrapping; no new retry-budget or terminal
   completion API. Existing route, frame, timeout and operation caps remain
   delegated to the real owner; this pure seam does not replace timers,
   schedule active connections or change actual limits.

Original route-zero trusted catchup batches up to 99; the existing
capability-free restore codec uses its own bounded 120-second reply
deadline and 32 restart cap. Ordinary archive range retry/retired-route
and native provider concurrent-reader caps are separate existing
policies, not interchangeable with the trusted restore channel. No new
literal countdown, retry/slot limit, payload decoder or clock is added
by this proposed arbitration seam test design.

## Exact source proposal binding

The named pure model test source `arbitration_boundary_tests.blood`
targets the exact proposed `workspace/arbitration/arbitration.blood`
SHA256 `9ee10b5205a32a357457e7038cfab118cdc91fd68bf19be01f4298e96675baa2`
(`kaspa.archive_request_arbitration` namespace, private `cap[]` package).
All tests are authored against this source's functions and typed error
precedence, using only file-local synthetic tags and private model fields.
No real owner is available from the tests. Ten intended named groups
cover the seven categories above, including lower/equal/higher epoch,
exclusive cross-kind roster conflicts, zero or exhausted local bounds,
descriptive whole-list count >99 (not a wire batch authorization), and
unchanged healthy tuple after cancellation/retry previews. Exact group
and assertion-source inventory is separate from any future execution
receipt. No results are present.

**No execution claim:** named source checks can only establish intended
pure conditional arbitration behavior if later independently reviewed,
compiled and run under a qualified separate scope. They cannot establish
actual response identity, genuine retry stream drain, concurrent reader
isolation, initial synchronization, durable pending-list/task authority,
consensus, current chain adoption, timeout measurement or readiness. No
new live authority, current permit, score, PR, compiler/VM/native test,
fixture import, host clock or socket is authorized by this proposal.
