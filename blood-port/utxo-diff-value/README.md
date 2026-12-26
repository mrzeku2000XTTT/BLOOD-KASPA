# Outer UTXO diff bincode value framing

Bounded Blood implementation of the pinned Rusty Kaspa v2.3.0
UTXO diff outer map framing (commit 2607c4629fe3eddad4e957247c6955358fc96e04).
This is the value beneath the versioned UTXO-diff row key, not that key,
a physical DB, a wallet, UTXO validity or diff algebra. It reuses the
**unchanged** already verified storage-value package's standalone
kaspa.utxovalue.Entry codec for every embedded entry.

## Exact representation derived from pinned source and captured fixtures

- UtxoDiff serializes its add map, then its remove map, each as
  little-endian u64 count followed by exactly that many key/value pairs.
- TransactionOutpoint key is 32 raw transaction ID bytes and exactly four
  LE u32 index bytes (the full 36 bytes). This is NOT the compact
  variable-width key for the standalone UTXO-set database.
- Legacy PreToccataUtxoDiff has exactly the original four-field nested
  PreToccataUtxoEntry: LE u64 amount, LE u16 script version, LE u64 script
  length, raw script bytes, LE u64 DAA score, one boolean byte.
- Current nested UtxoEntry adds exactly a one-byte Option tag (0 None,
  1 Some followed by the raw 32-byte covenant ID hash).
  No separate length or record wrapper is inserted.

Before decoding each embedded entry, compute its exact slice length
from its bounded script length and **explicit** row version. Call the
existing standalone decode_entry on that slice only. Legacy entry
contains no tail; current entry must contain the Option byte and all
Some hash bytes. This prevents the original standalone EOF-tolerant
reader trick from accidentally consuming the next map entry/count as
a covenant tag. Do not auto-detect the mode from value bytes; use the
row-key version policy. Empty add/remove maps are identical in both
formats.

## Ordering, bounds, API

Rust's original UtxoCollection is a HashMap and therefore map
serialization does not prescribe a single row iteration order.
decode_diff accepts arbitrary row order preserving its exact order and
reports whether already canonical. encode_ordered reproduces a supplied
ordered sequence; encode_diff deliberately sorts each side
lexicographically by **raw serialized 36-byte outpoint key**, including
the four little-endian index bytes, as a stable local representation.
This is a local deterministic byte convention, not a claim that original
arbitrary HashMap output is byte-identical on all runs. Both forms are
structurally valid map framing. migrate_to_current decodes explicit
legacy and emits canonical current bytes with covenant=None.

The public Diff/Record inputs store typed records and use explicit
Legacy or Current layout. The encoder preflights aggregate exact size
before allocating embedded payloads; decoder checks before each slice.
Bounds are 256 records per map, 65,536 script bytes per record (from
the existing Entry codec), and 4 MiB total serialized diff bytes.
These are resource policies of this bounded lab module, not Kaspa
consensus limits. Duplicate logical keys within either individual map
are rejected, including on decoding. Distinct add/remove maps may
contain the same outpoint (e.g., score change). This codec does not
check whether an operation is permitted by consensus algebra.
Truncated map count/outpoint/entry/script/option, invalid bool/tag,
invalid covenant width, oversized count/length/aggregate and trailing
bytes all fail closed. The strict malformed-data policy is intentionally
more conservative than permissive upstream UtxoEntry standalone
deserialization and HashMap overwrite-on-duplicate behavior.

## Evidence and independent comparator, exact limits

The pinned consensus/core/src/utxo/utxo_diff.rs and
consensus/src/model/stores/utxo_diffs.rs contain the **same actual
original bincode hex fixture** from the original pre-Toccata Rust
worktree: two adds and two removes in a noncanonical map order. The
independent Python serializer, independent std-only Rust serializer,
and Blood ordered encoder reproduce those exact original bytes and
decoded typed records. The original UtxoEntry pre, post-None and
post-Some frozen bytes also match exactly and are used in fixture cases.

Actual local bincode 1.3.3 / serde crates were not available; no crates
were downloaded and no full Cargo build was attempted. The Rust
reference compiler instead extracts the pinned original
TransactionOutpoint, UtxoEntry/UtxoDiff and shadow declarations
(serde/borsh/wasm attributes omitted) and **unchanged original**
From<PreToccataUtxoEntry> for UtxoEntry and From<PreToccataUtxoDiff>
for UtxoDiff conversion bodies. A standard-library independent
fixed-width serializer and HashMap conversion wrapper produce exact
ordered/canonical/migrated bytes, compared against independent Python
and original captured literals. This is not execution of the real
bincode crate, real DB library, or full Rust consensus. The original
captured fixture is exact byte evidence; synthetic cases extend testing
of declared grammar but are not fresh original bincode serializations.

The suite uses 29 typed public fixtures, including zero rows,
legacy/current, both Option states, mixed entries, same txid with
different LE index order and same outpoint on both sides. Rust/Python
ordered/canonical/migrated byte outputs match every case. Blood VM and
native reproduce them, test every truncation of fixed representative
legacy/current and Some cases plus the original legacy fixture, malformed
bool/tag/count/script, same-side duplicate and cross-side behavior,
256 maximal rows, 257 rejected and aggregate overbound encode/decode.
Prior standalone entry-codec tests rerun unchanged in both engines.
No raw captured network data, actual chain state, funds, private keys,
physical DB or current admission is involved.

## Reproduce

Use verified Blood 0.0.22, supported native compiler, local Rust
compiler. Run BLOOD=/path/blood RUSTC=/path/rustc ./test.sh NEW_SCRATCH.
The script checks all original and previous Entry source pins,
recompiles extracted conversion bodies and independent Rust serializer,
compares Python fixtures and exact frozen bytes, checks staged sources
and runs Blood check/lint, 7 VM/native tests and 9 prior entry VM/native
tests each, plus three compiler privacy denials. No dependency download.
