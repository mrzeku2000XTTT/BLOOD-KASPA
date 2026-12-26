# Versioned database row-key policy in Blood

This cap-free module ports a previously missing generic store-key
primitive from the pinned Rusty Kaspa v2.3.0 reference, commit
2607c4629fe3eddad4e957247c6955358fc96e04. It implements byte-key
construction, bounded version-aware row-key selection and insert/delete
**intent**, not a physical DB, value decoder, migration writer, cache,
actual consensus UTXO diff, or state authority.

## Exact key layout

The original database/src/key.rs::DbKey maintains a distinct prefix
length independent of the total byte string:

| Constructor/method | Physical bytes | Prefix length |
|---|---|---|
| new(prefix, key) | prefix + key | prefix length |
| prefix_only(prefix) | prefix | prefix length |
| add_bucket(bucket) | append bucket | grows by bucket length |
| add_key(key) | append key | grows by key length |
| add_suffix(suffix) | append suffix | unchanged |
| new_with_bucket(prefix,bucket,key) | prefix + bucket + key | **whole byte length** |
| new_with_suffix(prefix,key,suffix) | prefix + key + suffix | prefix length |

The add_key/new_with_bucket prefix accounting is intentional parity with
the pinned source, even though the names might suggest a logical row key.
Never derive prefix length from total physical-key length. Use the actual
supplied prefix and correct constructor for the intended store.

Blood new_key, prefix_only, add_bucket, add_key, add_suffix,
new_with_bucket, new_with_suffix, bytes, prefix_len and row_bytes
preserve those distinctions. The opaque DbKey cannot be forged with
impossible prefix length.

## Version-aware access keys

The actual original database/src/access.rs::CachedDbAccess has a
post-Toccata optional version suffix. For a fixed-width logical key:

- write key = store prefix + logical key + current suffix (if configured);
- version-aware has checks *any* prefix match, including unknown suffixes
  and malformed longer rows, so an insert cannot shadow a legacy or
  unknown row;
- legacy row with no tail selects the old decoder and does not rewrite the
  row after reading; exactly one current suffix byte selects the current
  decoder; an unknown version or extra tail fails;
- plain store uses exact point-get rather than interpreting extra tail
  bytes as versions;
- delete emits exactly current physical key first, then legacy key;
  plain store emits one key. This does not wildcard-delete other versions.

The original consensus/src/model/stores/utxo_diffs.rs owning store
calls has before both ordinary and batch insert. Concrete
utxo_diffs_layout() binds registry prefix 25, raw hash32 and current
suffix 1. Legacy physical key is exactly 33 bytes, post-Toccata versioned
key exactly 34 bytes. No value or covenant semantics are inferred.

layout(prefix,width,suffix) returns an opaque bounded layout:
prefix 1–32 bytes, fixed logical width 1–64, total DbKey limit 256,
at most 512 physical key claims per report. For a versioned store,
scan_bounds returns the mathematical half-open byte-prefix range
(seek lower prefix and shortest exclusive lexicographic successor).
prefix_bounds derives that successor by incrementing the rightmost
non-FF byte and dropping its trailing suffix. Empty and all-FF prefixes
have no finite upper bound; never wrap. This is an independently verified
mathematical helper, not an execution of the external RocksDB bounds
implementation. For non-versioned stores the range is descriptive only:
has/classify still use exact point-get semantics.

has, classify, write_key, insert_key and delete_keys operate on
supplied immutable public physical key claims. Classify returns
Legacy or Current **key layout**, not a decoded value. Insert rejects any
existing logical row. All outputs are bytes or diagnostic results: no
DB mutation, lock or concurrent insertion guard is issued.

Intentional strict corruption boundary: original read_versioned pulls
only the first iterator element, relying on its documented invariant
that there is at most one physical row per logical key. Blood refuses
multiple matching versions as Ambiguous while has still returns true.
Duplicate identical physical key claims cannot be a real RocksDB map
and are refused as DuplicatePhysicalKey. Both prevent silent shadowing;
these are documented differences from original behavior when invariants
are already broken.

## Real original method differential

generate.py pins five exact original source files, extracts DbKey
declaration/constructor/methods/AsRef, registry numeric enum and UTXO
diff suffix, actual unchanged original CachedDbAccess::has, read,
read_versioned, build_write_key, delete_both_layouts, and DbWriter
trait. It compiles these bodies in a Rust 1.85.1 executable using std-only
adapters from reference.rs. Adapters implement ordered immutable
BTreeMap prefix iteration, exact point lookup, always-miss cache,
synthetic decoder type tags and delete key recorder, not RocksDB, actual
bincode, real DB access or cache concurrency. Stub decoding merely
reveals which original decoder is chosen. Original physical-key
construction and delete calls execute unchanged. Original display body
is replaced by diagnostic hex formatting. No live database or real
deletion is attempted.

The separate deterministic Python byte oracle derives all 12 DbKey
construction cases and 148 versioned/plain cases independently.
Original compiled output matches that oracle byte-for-byte including
write key, prefix length, has, decoder dispatch and exact ordered delete
keys. All 32 intentionally dual-row corruption cases document original
first-only result and stricter Blood Ambiguous response. Blood VM and
native execute all 160 public byte cases and additional bounds/invalid
controls. External compiler probes deny forging opaque key/layout and
private helpers. Source-only fixture literals are synthetic public data,
not prior raw captures or private databases.

The next distinct persistent primitive is the versioned CachedDbItem
singleton live-first eager legacy migration policy, which differs from
UTXO diff lazy read dispatch. Actual outer pre/post-Toccata UTXO diff
collection bincode and physical atomic migration/cache consistency
remain separate tasks.

## Reproduce

Use verified Blood 0.0.22 with its compatible native toolchain and local
Rust compiler. Run BLOOD=/path/blood RUSTC=/path/rustc ./test.sh
NEW_SCRATCH. Strict source pins, compiled original/Python expected byte
comparison, fixture regeneration, Blood check/lint and VM/native4 tests
each, and four external privacy compiler denials. No external package
downloads or network access. See VERIFICATION.json.
