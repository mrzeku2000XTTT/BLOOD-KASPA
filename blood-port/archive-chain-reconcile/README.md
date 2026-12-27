# Typed generation-to-generation archival selected-chain reconciliation

Additive native Blood0.0.22 read-side adapter for the **existing** full
sealed historical joint UTXO/selected-map store. No new database, map
schema, active pointer, or synthetic writer; no modification to any
existing source checkout. The original public Custom450 Devnet archive
is skip-PoW, not a current TN10 admission or synchronization claim.
See OVERLAP.md for the read-only contributor comparison.

## Interface

`chain_reconcile(historical_reader,active_reader,from_pin,to_pin)`
returns opaque `ChainDelta` only after:

1. Previously sealed, actual Proof-derived typed endpoint readers have
   validated both complete physical joint states and their exact
   generation bindings. The old reader must be historical, the target
   the actual active archive generation. Same source and same private
   store are required.
2. The target's exact immutable predecessor chain must reach the old
   generation, within 128 revisions. Every intermediate marker's SHA,
   format, exact predecessor revision and paired state's exact manifest
   SHA, revision, row and previous-state link are checked. An old
   structurally valid staged orphan cannot constitute the active
   ancestry. Intermediate *page files* are not all re-derived here;
   the endpoint typed open already does complete page/state validation.
3. Find last common selected-path index in actual persisted pages
   with binary search. The common-prefix condition holds for complete
   selected-parent paths in the same exact original immutable Proof.
   Reciprocal lookups confirm the common ID in both endpoint maps.
   Equal UTXO roots or repeated selected tips never substitute for an
   exact generation or mean "no chain change."

`chain_reconcile_page(delta,from_pin,to_pin,removing,offset,limit)`
returns ordered page (1..128 bounded), common selected index+ID,
total removed and added counts, both exact generation pins, direction,
offset and optional next cursor. Removal is reverse-tip-first,
addition is common-child-first. Offsets are per direction; a terminal
page at count is empty. Each returned physical ID is cross-checked
against its reciprocal persisted index. Both exact endpoint guards and
full bounded lineage are rechecked before and after each page. Active
advance invalidates retained deltas even if the active tip later returns
to the same archival ID. APIs are Fs read-only, not network or current
state writes. The private struct/fields cannot be fabricated outside
the actual package.

This is a local serialized archive-reader contract, not hostile
filesystem trust, locking, concurrency linearizability, receipt
authorization from a hash alone, or production notification delivery.
No external/public P2P, wallets, funds, signing, or spendability.

## Actual verification

Use public base af165877c1a14147f301f0ef1d7136371c74806b (or a successor
with exact frozen upstream dependencies), verified Blood0.0.22, LLVM19
and private Linux network/PID namespaces. The package stages the
unchanged original full proof engine, existing writer and typed reader,
and additive `reconcile.blood`. Every staged source hash except
one temporary absolute fixture-path literal is pinned; deterministic
materialization is performed only on a private copy, never original
checkout. The actual source fixture compact records are 5,334,102 bytes,
SHA-256 f7c5bebea0f82986bab2c0e58d370504abcb11e490e93aeed5bd263d25973b73.
No downloaded executable or reconstructed fake Proof.

Native executable runs the actual unchanged 5,000-row Proof validation,
retaining original 691/692/695 checkpoints. Drives normal typed
initialize, prepare and commit for real six generations
692→691→695→691→692→802. For each active generation tests every historical
prior and itself (21 pairings), both removal and addition directions
at page sizes 5 and 128, checking every ID/selected index against the
independent original-source oracle. Tests 108 expected refusal
conditions: invalid limits/offsets, substituted pin, wrong reader mode,
stale held active reader and delta, corrupt intermediate joint marker
and corrupt intermediate paired state manifest (controls restore exact
original bytes). Each ordinary endpoint open uses the existing actual
typed full state, not raw oracle authority. Final physical files
(251 immutable objects plus one active marker) independently SHA-match
all 252 expected files from existing independently derived original
archive fixture receipt. One external typed caller compiles and three
private-field/constructor probes deny. Native compiler check, zero
Blood lint findings. Runtime uses only loopback in isolated namespace.
No VM substitute for actual native filesystem behavior.

## Reproduce

    BLOOD=/path/to/verified/blood ./verify.sh /path/to/BLOOD-KASPA/blood-port /private/new/scratch

Linux user+network+PID namespace support, native Clang/LLVM19 and Python3.
Existing input public source checkpoint files must be available. The
runtime creates a private empty tree. Never point the test at a real
node data directory. Source-only files; no executable or raw generated
archive/copied database included in this package.
