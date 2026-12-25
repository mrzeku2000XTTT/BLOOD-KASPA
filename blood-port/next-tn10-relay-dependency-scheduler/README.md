# TN10 source-bound orphan dependency scheduler

A concrete next stage after the exact relay/orphan-locator observer:
the pinned v2.3.0 official OrphanBlocksPool::get_orphan_roots async
method explores direct parents in FIFO order, globally dedupes on
discovery, expands known orphan-pool rows to their direct parents and
marks absent/header-only local consensus blocks as missing roots.

This native Blood component accepts prior opaque source-bound relay
observations as a **reported candidate roster**, not real orphan
membership. Each row uses independently decoded canonical header hash,
complete transaction-hash Merkle root, exact direct parent fields and
previous exact application records. Only actual prior opaque sealed
LocalAuthority determines known local bodies: one configured genesis.
Neither untrusted peer locator ancestry nor claimant-supplied known
hashes/status are used for parent expansion or local root suppression.
Actual archived C refers to both A and B, whose two shared parents
are deduplicated in precise BFS order; the roster order affects the
source digest, not root order. Irrelevant candidates do not alter it.

The opaque RootReview exposes target, ordered roster IDs, missing
roots, visited identities, traversed candidate ancestor order, actual
known local bodies, local summary and exact source window. The
KBRDEP01 digest binds actual local genesis/capture/checkpoint/optional
proof pins, exact raw application records, direction, timestamps,
windows, target and candidate roster order/content. This is a content
binding, not an issuer signature, stored generation, peer time or
authenticated chronology. A separate durable runtime gate must bind
it to the actual same persisted generation and verify expiry/recovery.

Bounds: 128 candidate rows, max16 direct parents per row, 2MiB cumulative
raw application bytes, max2048 visited identities; reject duplicate
pool or target membership, known-genesis diagnostic as an orphan,
malformed parent lists and cross-authority scope. All actual request,
retry, orphan insertion, authenticated MissingParents, current
admission, and sync flags remain false. No network or durable state
operations are performed.

## Direct reference parity

9 actual compiled exact extracted Rust async method runs using typed
stateless independent fixture inputs, with actual pinned header/body
archive A/B/C and local genesis known only. Ordered root outputs and
ancestor sets match; additional standalone Python FIFO oracle verifies
ordered visited/ancestor discovery and shared-parent dedup. Original
protoc reconstructs relay frames from previous independently checked
real historical header/body bytes. The explicit fabricated locator
genesis claim is negative structural testing, not a peer capture;
it cannot suppress a root. No proof of current ancestry or admission.

14/14 actual VM and 14/14 native Blood tests, static check passes.
Three informational needless_clone advisories concern only test
argument copies, no production lint findings. External namespace
forgery of RootReview is refused by the compiler (private struct).
56 vectors; 102 source pins. Original source and fixture provenance
in VECTORS.json. Reproduce vectors.py with restored port root,
pinned upstream repo and Rust 1.95.0; stage.py uses exact recovered
relay source and original dependency pins, then run Blood check,
lint, VM and native tests of workspace scheduler. Compare STAGE.json.
No public peer, signing, funds, mining, mainnet or actual node writes.
