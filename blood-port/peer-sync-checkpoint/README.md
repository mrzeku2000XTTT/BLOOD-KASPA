# Native Blood captured genesis sync-session checkpoint (offline evidence)

A new bounded **persistent evidence session** replays actual public TN10 genesis responses captured from a fresh isolated official Rusty Kaspa v2.3.0 reference, checks the exact configured genesis through the sealed Blood genesis-bootstrap package, and drives the previously implemented Blood IBD session's genesis-only transcript. It then stages separately labelled synthetic single-parent header/body witnesses with durable reopen, exact request/body correlation and fail-closed checks.

**No full-node admission or live sync.** Fresh authentic genesis is the only trusted bootstrap. Later records are merely structurally linked, hash/Merkle-bound transport evidence; their data are not mined, do not establish PoW/DAA/DAG/UTXO/script/covenant/consensus validity, and do not change or advance trusted genesis, virtual state, or any funds. No external peers, live TN10/Mainnet, mining, transaction creation/broadcast, keys, wallets, or submission. The source capture is a local public genesis read only; all session tests are offline and only actual native checkpoint file tests use the filesystem.

## Actual public genesis capture, not a reconstructed replacement

Earlier mixed reference proof validated identities but did not retain raw responses. This package separately reran that exact local-only v11 reference test using the prior verified `peer-rust-reference-sync-loopback` native Blood client, with capture-only staged stdout instrumentation. Official reference source/release provenance and exact checksums from [earlier mixed proof](../peer-rust-reference-loopback/README.md); same public release ZIP SHA256 `f5a1c54264bf7f663c71e3bb015b0224f4f02a19df6ef85f19fae68272c0752a`, extracted official kaspad ELF SHA256 `1f5a7f21727488f0b579fd996a6b900c228a01a751fd05d9465c79cce4c80899`. Only public genesis response bytes captured—no Version peer identifiers or other traffic. Fresh strong PID1/network namespace with kill-child, only lo, no external interface/IPv4 default route, fixed literal 127.0.0.1 ephemeral port, no outbound peers, DNS, UPnP, RPC or mining, temporary reference directories; recorded separate native PIDs and clean client/reference rc0, actual Rust flow and block/header/body request log witnesses.

`fixtures/genesis-capture.json` preserves the four **actual received KaspadMessage envelopes** (nested payload plus outer IDs). Each exactly matches separately encoded, original pinned schema protoc bytes; no raw response reconstructed and passed off as captured. Capture SHA256 is recorded in CAPTURE-FIXTURE-SHA256.txt.

| Actual response | Payload tag | response ID | Wire bytes |
|---|---:|---:|---:|
| IbdChainBlockLocator | 54 | 0 | 39 |
| DoneHeaders (equal-endpoint genesis range) | 43 | 0 | 3 |
| IbdBlock (full known genesis) | 13 | 23 | 231 |
| BlockBody (same known genesis) | 57 | 24 | 67 |

All four captured envelopes are checked against independent pinned public-source encoding byte-for-byte with libprotoc 3.13.0; each captured wire SHA256 and process/isolation metadata are in the capture receipt. Full block contains actual genesis header, not a fabricated nonempty header range.

## Session and persistence design

- `bootstrap(Capture)` decodes exact response tags/route IDs, uses native peer block/body/header decoders and actual independently correlated separate body, calls `kaspa.genesis_bootstrap.verify_fixture(.Testnet10, canonical_header, real_nested_body)`, verifies sealed VerifiedEmptyGenesis plus actual computed empty UTXO commitment and zero row count. Full block canonical coinbase/body and its ID must match separate body/immutable configured genesis. The raw nested header is extracted from the captured BlockMessage **after** native decoder verification, not reserialized.
- Drives existing `kaspa.ibd` **genesis-only replay**: actual locator with one independently known genesis status, actual DoneHeaders, no descendants, explicit header/body gate satisfied solely by exact sealed configured genesis, same routed body ID24, complete evidence. This is replay of captured messages, not a new networking action or an IBD claim. No synthetic descendant enters that session's external consensus-validated gate.
- `stage_header(mut session, wire, expected_hash)` accepts only a canonical default-route BlockHeaders envelope containing one header with exactly one level-zero parent equal to preceding observed evidence head, exact separate claimed hash and nonduplicate identity. Returns exact RequestBlockBodies protobuf envelope, route 200+prior evidence count; keeps pending raw header witness. This simple linear evidence subset rejects complex DAG parents/chunks, and does not check target/PoW, DAA or ancestry beyond this explicit single-parent link.
- `complete_body(mut session, wire)` accepts only BlockBody response with matching route, native full transaction hash Merkle root bound to pending header, then appends raw frame pair and clears pending. No consensus admission. `summary` separately exposes immutable trusted genesis, mutable **observed evidence head**, bounded received pairs and pending identity. Generation increments on header stage and body completion; limit four complete evidence pairs, one pending. Every wire frame <= 2048 bytes; image <= 32 KiB. These are lab caps, not protocol/consensus limits.
- `image` / `from_image`: KBSYNC01 magic; each genesis envelope length LE u32 and exact bytes; count u8; raw header length/data, exact expected hash32 and body length/data per complete pair; pending flag 0/1 and optional raw pending header+expected hash; BLAKE3 checksum32 on the image prefix. Reopen verifies checksum and exact sizes, replays entire sealed bootstrap and every header/body witness, and verifies re-encoded canonical image byte equality; no stored derived claims trusted. Checksum is accidental corruption detection, not authenticated state. A malicious actor can generate valid structural synthetic evidence; trusted genesis remains unchanged.
- `create`, `store_header`, `store_body`, `reopen` use the **real Blood stable durable file replacement API** `std.sys.Fs.write_durable(...,.Stable)` and bounded nofollow reads, verify the actual reopened exact image, reject stale expected generation/malformed content, reject create existing path/final symlink, and report CommitUnknown for ambiguous publication (caller must externally reconcile before retry). Trusted private directory and serialized single writer contract; no lock, ancestor-path hardening, power-loss simulation, RocksDB format, actual UTXO persistence, or verified crash durability claim.

## Independent later fixtures (not blocks mined or accepted)

Five public synthetic single-parent header/body examples derive from pinned genesis hash and known public genesis coinbase payload with conspicuous `/EVIDENCE-ONLY-N` suffixes. Parent links are consecutive independent keyed BLAKE2b canonical digests; payload/body hash and transaction ID calculated independently with Python from the pinned source serializer and original protobuf messages encoded via protoc. Zero fabricated work and fictitious context, not valid Kaspa blocks or actual chain history. Record manifest gives independent hash/root/parent and derived route IDs. Capacity four; fifth rejected. Tests cover wrong claimed hash, parent-gap, duplicate/multichunk, wrong route/Merkle, no body without pending header, stale/corrupt/symlink refusal and tampered claimed-hash snapshot even with recomputed checksum. Future genuine header/consensus admission must be separately proven.

## Reproduce and verification

Verified with Blood 0.0.22, staged Clang 19 Linux amd64, libprotoc 3.13.0. Reproducible source staging verifies 46 exact source fingerprints, earlier stream and IBD transitive snapshots and actual capture file SHA256. Source schemas/genesis metadata pinned in archive; no new third-party dependencies. Prior packages not modified. The capture script additionally verifies previous runtime source identity and deterministic, output-only staged instrumentation.

```sh
# Pure VM tests, source fingerprints and fixtures; no network/socket or reference binary needed:
python3 verify_checkpoint.py --blood /absolute/path/to/blood --protoc /absolute/path/to/protoc
# Adds real native temp checkpoint file create/write/reopen tests:
python3 verify_checkpoint.py --blood /absolute/path/to/blood --protoc /absolute/path/to/protoc --native
# OPTIONAL fresh isolated capture (not needed to reproduce saved offline tests):
# capture_checkpoint.py --blood ... --reference-zip /verified/official/asset.zip --receipt /separate/new-capture.json
```
Use dedicated writable TMPDIR; native toolchain and Linux unprivileged user/PID/network namespace required only for optional capture. Deliberately save fresh re-capture separately (actual PIDs/port change; static archived receipt SHA stays pinned unless intentionally regenerated). Official archive/native binaries/temp directories are not shipped; no runtime download in scripts.

**Actual native reference capture 4/4 response frames byte-identical to independent protoc, real Rust reference log evidence verified, pinned local reference clean stop; capture client code check/lint zero. Session check OK, lint 0, 6/6 uncached pure VM tests and 8/8 native tests** (six pure and two actual native durable temp checkpoint cases). Captured public genesis bootstrap and IBD transcript replay verified; fresh synthetic evidence progression and actual pending/completed checkpoint reopen verified. Trusted genesis never advances. Source, exact capture receipt and generated fixtures only; no test scratch, binaries, archive or persistent state files retained.
