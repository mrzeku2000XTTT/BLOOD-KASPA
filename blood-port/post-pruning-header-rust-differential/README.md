# Post-pruning header insertion: original Rust vs Blood

Pinned Rusty Kaspa 2.3.0, commit
`2607c4629fe3eddad4e957247c6955358fc96e04`; Blood 0.0.22,
Clang/LLD19.1.7. Actual original Custom450 Devnet **skip-PoW archive
only**. No current sync, production node adoption, accepted status
publication, physical database/UTXO write, mining, signing or funds.

## Scope and important distinction

The previous original compiled-Rust application test proved that two
actual compact archive proofs produce the same retained structural
layout as Blood. It did **not** prove that a fresh syncee has enough
history to execute ordinary header validation. This module exercises
the exact original selected post-application header-processor methods
using those actual same retained structures, and separately measures
what additional historical evidence is necessary.

Original method bodies compiled: isolation (version, clock, direct
parent constraints, origin guard), parent status/relation guards,
`validate_trusted_header`, `validate_header`, processing context
construction, cached GHOSTDAG lookup, pruning-future, DAA, bits,
blue score/work, median timestamp, mergeset limit, bounded merge
depth/finality and indirect parents. The original
`ParentsManager.calc_block_parents` and original selected-depth
algorithm execute too. Original ordered-map/small-vector dependencies
use ordered std vector adapters; the algorithm is unchanged.
Original `expected_header_pruning_point`, pruning sample and
`verify_header_pruning_point` methods also execute on complete
original source sample-history. No full Cargo node was compiled:
semantic in-memory relation/status/cache/depth stores, deterministic
archive clock at actual relay timestamp and measured original block
levels, explicit archival skip-PoW behavior (no new PoW calculation).
Database batch insertion is modeled; no real persisted status or
UTXO qualification is issued.

Actual compact point206/relay657 uses the exact previous observed
115-header original archive IBD roster through high320. Its canonical
header hashes are from the independently verified original source, and
its roster is pinned to the previous actual isolated native capture;
this new module doesn't establish new transport. Compact point602/
relay1052 uses an independent original archive ancestry-difference
roster through high720 (117 headers), not a received stream.
Both original layouts still match the exact previous structural
digest. Both points use the same archived Custom450 rules and the
same exact original trusted/chain-segment construction.

## Results

| Measured archive-only result | point206 -> high320 | point602 -> high720 |
|---|---:|---:|
| Trusted header validation/model statuses | 77 | 67 |
| Proof-only level0 rows with no trusted status | 98 | 93 |
| Already-trusted overlap | 6 | 0 |
| New conditional GHOSTDAG, DAA/bits, indirect parents | 109 | 117 |
| New headers passing full cold ordinary validation | 0 | 0 |
| First cold refusal | row211 (7/27 PMT) | row603 (7/27 PMT) |
| Strict status-lane PMT rejection | 2 | 2 |
| Strict status-lane missing-parent rejection | 104 | 112 |
| Strict status-lane invalid-parent rejection | 3 | 3 |
| Complete original ancestor supplement seed | 211 | 603 |
| Complete original supplemented contextual header pass | 109 | 117 |
| Missing pruning-sample map on cold trusted/header-only path | 109 | 117 |

The strict lane never inserts an unsuccessfully validated header. The
separate conditional lane continues only to measure each header's
available context, explicitly hypothesizing earlier header status;
it is never treated as admission. The full reference lane uses only
the complete genuine original ancestor closure of the actual trusted
body owners, independently recomputes that prehistory's GHOSTDAG
and sample pointers, then validates each new candidate in original
order. All newly tested headers remain below processing point +128
blue-score and have no red blocks; original depth/finality return
ORIGIN in this scope. No general red or longer-depth import claimed.

These particular archives demonstrate why an ordinary validation
gate cannot equate retained GHOSTDAG/DAA with a complete cold PMT or
a status record. Both first cold PMT walks terminate at ORIGIN with
only seven samples; later strictly processed candidates fail through
actual parent status dependencies. These archived tiny DAA windows
are **not** the current official TN10 configuration.

There is another separate distinction: the declared header
`pruning_point` and the first direct parent equaling selected parent
are **chain qualification rules**, not standalone header validity in
this pinned upstream. Trusted header validation does not write a
pruning-sample map, DAA/PMT cache or depth context. The actual
processing pruning point and historical declared pruning point are
not interchangeable (e.g. point206 processing, original row211
declares genesis). The new pure Blood sample helper explicitly
refuses a missing prior pruning sample, without inventing it from
header or GHOSTDAG metadata. Complete original source reconstruction
allows exact qualified *numeric* sample/declared-point comparisons,
not actual virtual UTXO validation or chain admission.

Every original per-row normalized record includes selected parent,
ordered blues/reds, sparse anticone-size map, score, work, DAA,
bits, full difficulty window, cold PMT availability, exact indirect
parent sets, supplemented median/window, original pruning sample
and expected declared point, and modeled depth/finality. Blood
independently reproduces the entire normalized original Rust
transcript, with original cold/status outcomes and exact parent
sets. Also checks previous independent p206 Blood receipt (all
109 new GHOSTDAG and DAA/PMT fields), previous full-source original
numeric receipt, and both previous original application digests.

- p206 normalized: `3d0e036e9e696392c298cfaa8bc7d6bfccc276f9e13167357496078c814fc07f`
- p602 normalized: `4da95b9ecf3d200f79ee40b3a883cfd19308a4debf7a6f9cabbb4b2141e19dc5`

The archived p602 compact proof still fails actual original compact
MLS comparison against p402 (previous independent test); this
diagnostic verification does not change that refusal.

## Native API and verification

`kaspa.scalable_proof.review_archive_post_headers(data,pin,descriptor,cover,high,order)`
returns opaque `PostApplyReview`, and `post_apply_report` returns
read-only diagnostics. The exact pinned archive source and genuine
sealed descriptor/cover bind the context. The supplied order must be
the complete actual canonical ancestry difference in parent-first
order, no omissions or duplicate rows, with bounded all-blue
candidate scope below merge depth. A staged private extension of the
prior exact structural helper retains its reconstructed LocalDag
instead of discarding it, and matches the old structural digest.
Prior source files remain unchanged. The public
`post_current_admission` always refuses. Two external privacy
controls refuse both a fabricated review and hidden status helper.

Fresh Blood native 2/2 (including exact actual 226 new headers and
two malformed candidate-order refusals); VM 1/1 (five status-order
assertions); check/lint zero; original Rust 12 additional explicit
header-rule negative controls, both actual output files and the prior
application output byte-identical on repeat. Qualification wrong
pruning-point control is intentionally not an assertion that the
header itself fails ordinary header validation.

`COMPARISON.json.gz.b64` is the deterministic compressed complete
per-row comparison. `compare.py --check` regenerates and checks it
and the Blood test fixture from the actual original Rust output.
Prior toolchain source receipt:
`../ghostdag-rust-reference-differential/TOOLCHAIN-RECEIPT.json`.

Reproduce with the previously checksum-pinned native toolchains:
 
    python3 run_reference.py --stage /path/to/stage --rustc /path/to/rustc
    python3 compare.py --rust-stage /path/to/stage --check
    BLOOD=/path/to/blood python3 run_blood.py --rust-stage /path/to/stage --engine vm
    BLOOD=/path/to/blood python3 run_blood.py --rust-stage /path/to/stage --engine native
    BLOOD=/path/to/blood python3 run_blood.py --rust-stage /path/to/stage --engine privacy

Reference extraction pins all original source files and reused source
ledgers; exact selected bodies with explicitly documented semantic
adapters, archive-only. Primary reference:
https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/header_processor
