# Pruning UTXO streaming: original Rust method differential

Rusty Kaspa v2.3.0 (`2607c4629fe3eddad4e957247c6955358fc96e04`), Blood 0.0.22.
This package compares the original pruning UTXO stream conversion, MuHash accumulation, exact current physical row format, and root/position preflight with a new bounded Blood-native immutable prefix review. No current network state, current pruning authority, physical DB mutation, or consensus status is issued.

## Real evidence

Two already observed isolated archived Custom450 Devnet skip-PoW snapshots, each exactly field25 + field34 Done:

| Original row | UTXOs | Header MuHash commitment | Normalized physical row bytes |
|---|---:|---|---:|
| 206 | 198 | `1daf1e647c567efc8946989647ec121efa636710ab7bb94feba62efe844f35a1` | 21986 |
| 602 | 987 | `f975b3bf10b3768557b7e66fc5a8e3ec04d275346672cdd3e45d5247806d3085` | 109565 |

The previous immutable snapshot fixture generator checks exact source/capture pins and actual historical header commitment and UTXO wire bytes; its prior full source ledger is verified. Original Rust native execution is repeated with the exact same normalized 537,820-byte output SHA-256 `e4e75cce85a02f88440eb0740f01d60a923da38028c39280c08c4852243e6d40`. The separate Python oracle re-encodes every physical key and current bincode value from the captured wire, compares *all bytes* against modeled original DB rows at eleven emitted accumulator/map points, and independently checks the keyed BLAKE2b MuHash finalization of each normalized 384-byte accumulator. Blood tests compare the original byte lengths/digests and roots, exact physical key order and accumulator bytes (SHA-256 of the 384 bytes), one original-wire partition and four arithmetic-only partitions per point. Original p206 arithmetic partitions are 1/32/64/101 rows and p602 100/250/500/137; these are not observed sender wire partitions.

A clearly synthetic 1000-row exact boundary incorporates the 987 p602 rows and thirteen artificial rows across 1–4 byte physical output index widths, including 0 and u32 MAX, one covenant ID Option, and an artificial commitment; no original 1000-row snapshot claim. The original seek iterator returns 1000 sorted rows and then zero when seeking from the last key with skip-first. Also tested a synthetic noncanonical sequence of 99 empty chunks solely for original receive ACK arithmetic, not a valid honest sender transcript.

## Exact original methods and limitations

The stage extracts actual pinned source method bodies for `PruningPointUtxosetChunkStream::new/next`, typed protobuf `TryFrom`, `UtxoKey` conversions, underlying `CachedDbAccess::write_many/write_many_without_cache/build_write_key`, `DirectDbWriter`, `DbUtxoSetStore` write/clear/iterator/seek and previous verified actual original MuHash3072 implementation/hash functions. `Consensus::append_imported_pruning_point_utxos`, clear, stable access and get-pruning UTXOs are compiled. The original `VirtualStateProcessor::import_pruning_point_utxo_set` is compiled only through pruning point/root validation, the position marker, clearing virtual rows and copying pruning rows; subsequent virtual/own-block validation, data/status commits and stable=true are deliberately not run. The original sender source constants 1000 rows and 99 chunk ACK cadence are exact pinned source; seek methods execute, full asynchronous sender not executed. `RUST-SOURCE-PINS.json` records all original and staged sources (incl. exact prior snapshot ledger).

Adapters: ready-only in-memory router/timeout, typed public protobuf structs, original previous arithmetic and system lib adapter, explicit bincode value bytes (also compared independently and via Blood's previously verified codec), ordered in-memory byte DB and event trace, modeled cache and mutex stores. Not RocksDB, serialized original serde/prost execution, actual Rust network, real clocks, full import pipeline, live consensus, or crash recovery. On both positive fixtures, original low-level modeled order is: stable flag false ([60]), clear pruning rows ([11]), direct puts; matching point/root; position ([12]), clear virtual rows ([27]), copy all rows. Stable remains false. Failed duplicate root and wrong point must not emit position; an interrupted one-row prefix never gets a position or virtual state. No existing stale position recovery claim.

**Semantic differences intentionally preserved.** Original receiver does not enforce canonical sorted key order or require a short chunk before Done: reversed unique original rows pass MuHash preflight and direct observation accepts Done after a full 1000 rows. Duplicate keys overwrite the same modeled physical row yet multiply MuHash again, so original final root preflight refuses on actual snapshot commitment. Original honest sender's seek order and mandatory final short/empty chunk make Blood's existing `kaspa.pruningwire` stricter: duplicate/regressing key refused immediately, full chunk followed directly by Done refused, short followed by another data chunk refused. Native actual/synthetic tests verify strict Blood behavior, explicit Done and root guards. Original typed conversion also refuses missing outpoint, script version >u16 and invalid nested covenant hash. These are deliberate stricter local evidence rules, not a claim that the original receiver rejects equivalent fragmentation.

## New Blood API

`kaspa.utxo_prefix.begin`, `append` accept explicit caller point and commitment and typed rows. 2048 rows, 64 partitions, 4 MiB bounded physical row bytes. Append rejects nonmonotone trimmed keys including all duplicates before replacing the immutable prefix. `report` returns computed canonical normalized MuHash, physical map SHA and exact byte length, last physical key, counters, root match, false current authority. `checkpoint` produces a diagnostic prefix digest record; `reopen` replays caller-supplied independently sourced exact ordered chunks and compares the record, never deserializes an accumulator into privileged state. No physical disk writes or imported authority. `arithmetic_complete` requires nonempty chunk sequence and root match. `bind_wire` requires the existing opaque strict `kaspa.pruningwire.UtxoReview`, and exact point/root/row/chunk match. A `WireReview` is only mathematical evidence; its current-import method refuses unconditionally. Fragmented arithmetic prefixes cannot impersonate the observed one-chunk wire. No status/authority promotion.

## Verification

Use pinned Blood v0.0.22 and the existing verified LLVM/native configuration; use the prior Rust reference toolchain (rustc 1.85.1, local pinned reference dependencies). From this package:

```sh
python3 run_reference.py --stage /tmp/utxo-rust-stage --rustc /path/to/rustc
BLOOD=/path/to/blood python3 run_blood.py --stage /tmp/utxo-rust-stage --engine vm
BLOOD=/path/to/blood python3 run_blood.py --stage /tmp/utxo-rust-stage --engine native
BLOOD=/path/to/blood python3 run_blood.py --stage /tmp/utxo-rust-stage --engine privacy
```

Both original and Blood consume previously verified archival wire fixture bytes; no network or wallet. `COMPARISON.json` and `golden.blood` are regenerated by the comparison oracle, not from Blood outputs. Original source pins also include the previous snapshot package ledger. Only compact source, exact comparison/verification receipts and test logs are distributed; original large output is reproducible, not retained in the package.
