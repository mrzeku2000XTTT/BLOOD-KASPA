# TN10 local transaction relay request ownership lifecycle

Exact pinned Rust v2.3.0 RequestScope retry and release audit:
REQUEST_SCOPE_WAIT_TIME is one second, retry requires strictly
now > timestamp + one second and not obtained. The transaction
receive loop never calls report_obtained; each scope drops after
its ordered Transaction/NotFound response, or the rest drop after
error/disconnect. The reference RequestScope::Drop removes by hash,
not a unique owner token. The actual compiled deterministic reference
test demonstrates an old scope dropping after retry removes the
new map entry, permitting a third acquisition; old report_obtained
can mark a newer entry. This is a narrow verified reference behavior,
not a claim of exploited network failure.

Our source-only local diagnostic uses the exact strict retry predicate
but **intentionally guards the stale ownership edge** with owner+job
token, current response index and last observed time. A stale cloned
job cannot cancel a progressed job; an old owner may disconnect
or fail without releasing a newer owner's superseded lease.
This strengthening is clearly distinct from reference's drop-by-ID
behavior; no claim of strict parity on the stale drop race.
In-flight filter derives exclusively from current diagnostic registry,
not caller-supplied in-flight facts. Actual local genesis authority,
generation/source/lifecycle/protocol owner scope, exact previous
opaque transaction capture inventory/plan/request/response correlation
are bound; success releases only exact requested identity/current token
after the prior full canonical transaction or strict NotFound response
decoder. Wrong identity/malformed response releases remaining owned
diagnostic scopes, not another successor's. Duplicate inventory IDs
acquire once, one in-flight batch per owner, max 1024 active IDs and
16 jobs, explicit local monotonic expiry 120-second per-read and
900-second full capture horizon. **Local expiry is separate from the
upstream one-second retry interval; retry never implies timed deletion.**

Registry and Job are opaque, but this is still an immutable/local
diagnostic execution context, not a persisted live authoritative
registry. Caller can clone a diagnostic registry and replay separately;
a real runtime would need one transactionally serialized owner map
and persisted generation checks. Actual current near-sync, real
mempool status, authenticated request-scope state remain unavailable.
All requests, current admission/mempool, sync authority flags false.
No external peer, wallet, funds, signing, mining or node storage writes.

13/13 actual Blood VM and 13/13 optimized native, zero lint; two
expected external private struct forgery compiler refusals. Eleven
actual compiled exact Rust RequestScope method events with deterministic
clock and typed stateless mutex wrapper, including strict boundary,
old Drop and report-obtained behavior, multiple scope ordered
release. 27 original protobuf vectors/previous archived transaction
canonical ID and hashes (genuine signed historical body bytes, all new
envelopes reconstructed illustrative only), 104 staged source pins.
Canonical TransactionNotFound replies are peer claims, never authenticated
negative mempool state. Reproduce vectors.py with exact pinned reference
and Rust 1.95.0; stage.py with restored BLOOD_RESTORED_PORT_ROOT;
Blood check, lint, VM and native release tests lifecycle. Separate
forge-denial fixture requires expected compiler refusal.
