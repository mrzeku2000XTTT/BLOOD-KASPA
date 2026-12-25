# TN14 QuHash: event rows, buckets and commitment byte framing

This is a pure Blood implementation of a **bounded prerelease primitive**, not a complete QuHash implementation or a TN14-ready node. Stable TN10/v2.3.0 MuHash remains untouched. No hashes, consensus or UTXO decisions, proofs, networking, files, signing or transactions are executed by this package.

## Upstream audit and boundary

Official Rusty Kaspa prerelease [v2.3.0-tn14.1](https://github.com/kaspanet/rusty-kaspa/tree/e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff), commit `e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff`. Exact [crypto/quhash/src/lib.rs](https://github.com/kaspanet/rusty-kaspa/blob/e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff/crypto/quhash/src/lib.rs):
- Git blob SHA-1 `03e3e4f801c703950048d6c2d4d004736f0a2591`.
- File SHA-256 `ef04fe926ea15f40194b46517a946ba0df110c94eae3241781c43dac9f436ca7`.

QuHash commits to an ordered succession of nonempty mergeset-update frames. The queue stores create/spend events. Each frame groups events into 64-event pages and forms a tree with an unmatched final subtree carried upward (not duplicated). Frame links bind event count and frame root; the cursor commits active length, retained-frame count and skip count, but not the local sequence ordinal. Explicit bucket counts are intended to help detect omissions when exporting UTXOs by key ranges. The upstream queue's spend matching, full-frame reconstruction and proof handling are additional requirements. Counts or framed bytes alone do not prove complete UTXO state.

The internal digest width is 48 bytes. Only the block header commitment width is 32 bytes. The upstream internal BLAKE2b domains `QuHashRecord`, `QuHashPage`, `QuHashNode`, `QuHashLinkFrame`, `QuHashInit` use **personalization**, not key bytes. The cursor's separate `QuHashRoot` hasher is implemented in kaspa-hashes (not duplicated here). A companion package supplies the experimental hash primitive separately. Upstream's own TODOs warn that domain-construction details may change before activation; this package is only valid for the pinned prerelease.

## Exact byte contracts

- `event(kind, tx_id, digest)`: needs exactly 32-byte outpoint transaction ID and 48-byte digest. Tag is the high seven bits of the first ID byte, shifted one place, plus event kind in the low bit (0 = Spend, 1 = Create). In both cases use the **affected outpoint transaction ID**, not the spending transaction ID. It must be in raw consensus byte order. All 256 tag bytes are representable. `decode` strictly accepts only one 49-byte event; `encode` returns exactly its tag plus unchanged digest.
- `empty_histogram`, `restore_histogram`, `increment`, `try_decrement`, `count`, `first_nonempty`, `is_range_empty`: exactly 128 unsigned counters. Empty decrements leave state unchanged. Malformed widths, invalid bucket/range, and overflow refuse without mutation. The Rust increment panics at overflow; Blood's returned error is a deliberate defensive mismatch. Restored caller counts are untrusted, not a validated UTXO state. A range is start-inclusive/end-exclusive; an empty valid range is empty.
- `page_preimage`: 8-byte little-endian count followed by exactly `count` raw 49-byte events in caller-provided order; requires 1–64 events. The reference internal page hash could be called with an empty slice, but no empty frame is appended, so the lab rejects it.
- `link_preimage`: 48-byte preceding endpoint + LE u64 positive event count + 48-byte frame root = 104 bytes. No actual link is computed. No frame count is silently inferred.
- `cursor_preimage`: 48-byte head + 48-byte tail + LE u64 length + LE u64 frame count + LE u64 skip = 120 bytes. A zero-length queue must have zero skip and frames and equal endpoints. A nonempty queue needs at least one retained frame and at least one active event per retained frame; the local next ordinal must be no lower than frame count; length + skip cannot overflow. `first_seq` exposes the checked subtraction separately. These are only **necessary local invariants**; no retained frame list is authenticated or loaded here. No local ordinal is included in the commitment bytes.

## Reproduction and actual differential

A separately compiled Rust oracle uses extracted, unmodified original bodies of `Bucket` and `BucketHistogram`, `Event` methods, `HasherExtensions`, `page_hash`, `link_frame`, `Cursor::commitment`, and `Cursor::first_seq`. The two hashes use initialized fixed-width array adapters and size/alignment-asserted 49-byte views equivalent to the original event representation. Hash states are **recorders only**: they capture the exact byte updates and internal domain arguments, and return a dummy zero digest to satisfy the original function signatures. The digest output is never used as an expected QuHash commitment. The cursor root recorder label is deliberately not a cryptographic algorithm claim.

The generated differential fixtures compare all 512 combinations of 256 raw first bytes × both event constructors, round-trip exact 49-byte representations and bucket IDs, 384 actual histogram mutation/range steps across all 128 counters, four page preimages (1,2,63,64 rows), five link preimages (including differing byte order and u64 boundaries), and four cursor preimages + local oldest ordinals. The cursor fixture pairs have distinct local ordinals but identical committed bytes. No live headers or wallet material are involved. Checked-in fixture bytes are compared to the fresh upstream executable before Blood builds. Separately, Blood rejects bad event lengths, invalid indices/ranges, malformed cursor shapes, arithmetic overflow and zero-count frames; repeated same-bucket updates are tested.

Use verified Blood 0.0.22 and Rust 1.95.0 toolchains, a supported clang/lld, and an already available exact pinned source file:

```sh
python3 -B verify.py --quhash-source /path/to/crypto/quhash/src/lib.rs --blood /path/to/blood --rustc /path/to/rustc
```

Each execution stages sources in a temporary workspace and uses uncached offline VM/native tests. No installer or network use.

## Next gate

Compose this byte framing with independently verified domain hash primitives, compare actual published nonempty-frame/cursor commitments, then implement the ordered frame tree and FIFO queue/spend matching. Authenticate complete retained frames, chain endpoints, UTXO records and bucket-count exhaustion before any TN14 snapshot import. None of the current local framing tests authorizes that, and TN10 remains a distinct compatibility profile.
