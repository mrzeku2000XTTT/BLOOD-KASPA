# TN14 QuHash bounded selected-parent queue transitions

Pure Blood implementation of the pinned QuHash cursor and `Queue::apply` algorithm, building on the actual tested [event framing](../tn14-quhash-lab), [digest primitives](../tn14-quhash-hash-lab) and [sealed frame composition](../tn14-quhash-compose-lab). None of those algorithms is duplicated. This is a bounded isolated review of synthetic net events from an observed empty queue: no database, transaction admission, live state, external checkpoint import, network, wallet or funds. Stable TN10/MuHash remains independent.

## Exact reference

Rusty Kaspa [v2.3.0-tn14.1](https://github.com/kaspanet/rusty-kaspa/tree/e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff), commit `e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff`:
- [crypto/quhash/src/queue.rs](https://github.com/kaspanet/rusty-kaspa/blob/e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff/crypto/quhash/src/queue.rs). File SHA-256 `79425f521e86fb929291d756c941a83f0fdf14b233ace0a1a14dc1e2405a4aeb`, Git blob `e0e97b371793980ebb4379100c16ff71bac225a6`.
- [crypto/quhash/src/queue/tests.rs](https://github.com/kaspanet/rusty-kaspa/blob/e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff/crypto/quhash/src/queue/tests.rs). File SHA-256 `2ec1b52efdb88374d404af5fa113fe153c9dcd9381cebf4bcd6e2300908e1f0a`, Git blob `45cf631cc406748898feac0f6629951a81a02c66`.
- Previous exact `crypto/quhash/src/lib.rs` (cursor methods, event and frame types; SHA-256 `ef04fe926ea15f40194b46517a946ba0df110c94eae3241781c43dac9f436ca7`), `crypto/quhash/src/tests.rs` (published literal cursor vectors; SHA-256 `6f163c636a8d887748301ade835a8e4912adba346606ae535613976f902e972c`), and `crypto/hashes/src/hashers.rs` (cursor root hash domain; SHA-256 `b3124b9b25dde0af11f4fa989e10a0abc2b06ea25571e3564de24cbca0deb6ce`).

## Transition semantics

`initial` constructs the empty queue. The public opaque Queue has an immutable local tape of ordered frames, exact sealed frame hashes and predecessor/successor endpoints, local ordinals, cursor and spend markers. `apply(parent, events)` treats all supplied events as a single ordered net mergeset; no mutation of the parent escapes an error.

1. All spends are marked up front. This is essential: a later spend in the same mergeset can consume a creation during an earlier spend's head scan.
2. Each original event is appended to the pending tail. A spend inspects at most **six inherited active events**, not new pending events. An inherited creation with a current marker consumes it; a creation with a parent marker removes that marker; an unspent creation rotates unchanged into the pending tail. Inspected spend events are discarded.
3. As original retained frames drain, their exact frame link becomes the head endpoint. A partially consumed frame retains its complete bytes and original root; its skip count moves by one. Ordinals remain monotone. Inherited queue exhaustion removes pending spend events and preserves the order of pending creations.
4. One nonempty pending frame is appended using the previously verified frame composer. An empty pending tail adds no link and does not advance the ordinal. Applying the marker diff removes prior markers and inserts remaining new markers. The output is another sealed local Queue plus copied appended rows, added/removed marker lists and logical scan counts.

The opaque state checks each retained frame's matching ordinal, predecessor link, count and total active length/skip invariant, and validates marker consistency against its actual active event list. `cursor`, `commitment`, `active`, `markers`, and the `Update` accessors provide read-only snapshot copies. No public append/consume helper can bypass `apply`; the private tape helpers are exercised in upstream's separate raw cursor tests. Logical frame/marker read counters reproduce the cached-head and parent-marker query behavior of the original test reader, not physical IO counts; this in-memory review additionally inspects its entire bounded state.

Upstream expects consensus-valid net events (one event per digest in a mergeset, once created/at most once spent). This package does not have that authoritative UTXO validation. It deliberately uses an extra bounded auxiliary history of every digest seen since its local empty origin, with bucket and observed live flag, to check those input assumptions. It refuses duplicate digest in a batch, recreation even after drain, unknown spends, double spends, and changed bucket. This history is **not a UTXO database or proof**, and does not imply owners/value/scripts are valid.

Caps: 257 net events and 257 events per resulting frame, 32 retained frames, 512 retained rows **including consumed prefix**, 512 observed distinct records over the entire lab history. Appending after ordinal exhaustion rejects. Limits, corruption and unsupported operations return explicit errors; there is no live pruning, network or fallback. The original protocol can exceed these deliberately conservative local bounds.

## Actual reference differential

The verifier compiles the original pinned `Event`, `Frame`, `Cursor` methods including append/consume, page/tree/frame/link code, and the original `queue.rs` trait/algorithm with their existing control flow unchanged. Harness substitutions are explicit:
- initialized raw fixed-layout 32/48-byte representations and size/alignment-asserted 49-byte event views instead of zerocopy wrappers,
- standard Rust HashSet instead of hashbrown (compared as unordered marker sets),
- actual independent CPython `hashlib.blake2b` subprocess adapter for the reference hash states using the original personalization/key arguments. **Real cryptographic digest bytes**, not the earlier byte-recording dummy or a Blood output oracle. This is a narrow executable extraction, not the full Rust crate or a node.

All five original `queue/tests.rs` tests run via `rustc --test`: FIFO across batches, later-spend priority, exhausted-parent ordering, empty diff/no reads, and missing second frame refusal. A separate actual compiled executable emits 21 exact per-step receipts for the four deterministic published campaigns (including the entire FIFO campaign), with final and intermediate cursor length/frame/skip/next ordinal, both endpoints, commitment, exact active and appended event ordering, added/removed/current marker sets and logical frame and marker reads. Blood compares every field to checked-in freshly generated values. The reference test digest pattern is the original repeated-byte synthetic pattern; compact event receipts are expanded back to the exact 49-byte representation in the Blood assertions, not just compared by digest ID.

Additional Blood raw-tape checks compute the published 129-event full, partial and drained cursor commitments and the split 64+65 frame commitment through the actual append/consume implementation. Defensive cases include invalid net batches, bucket, corrupted inherited frame roster, empty/oversized/cap/overflow behavior and immutability on failure. The external compiler privacy probe checks that an unrelated package cannot substitute an unverified Queue literal. No runtime code contains a native Python/Rust dependency: those are verification-only.

## Reproduction

Local verified Blood 0.0.22, Rust 1.95.0, Python 3 and compatible clang/lld. Supply exact official files as `quhash.rs`, `quhash-tests.rs`, `quhash-queue.rs`, `quhash-queue-tests.rs`, `hashers.rs` in one directory:

```sh
python3 -B verify.py --sources /path/to/pinned-source-files --rustc /path/to/rustc --blood /path/to/blood
```

All five source-file hashes and both fetched queue Git blob digests are checked. All three sibling implementations are independently SHA-pinned. Fresh Rust receipts must match the checked-in fixtures. Builds stage in a temporary offline workspace, then actual Rust tests, Blood check/lint, VM/native tests and compiler privacy probe run. No remote code install or publicly connected node.

**Still required:** verify actual UTXO record serialization and authenticated input selection; retain/validate real parent frame/marker data with fork-aware ordinal resolution and complete persistence/recovery; build and independently verify snapshot range/omission proofs and genuine TN14 sync. No live or post-quantum safety assertion follows from these bounded arithmetic tests.
