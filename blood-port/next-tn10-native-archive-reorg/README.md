# Native archive-only sibling selected-chain reorganization

This is a bounded, reproducible archive-only integration checkpoint, not the
full current TN10 consensus node. The user goal remains independent Blood
implementation of the same Kaspa protocol, validated against the original
Rust implementation. The exact prior checkpoint, raw fixture and existing
current-store behavior are preserved.

## Source and checked archive transition

Apply `overlay.py PRIOR_25_WORKSPACE RECOVERY_SOURCE NEW_WORKSPACE` to the
verified native25 workspace. The previous source ledger is immutable.
The source-only overlay retains already opaque prior qualification and
adds the selected sibling review, exact historical source reader,
archive-only physical pair and a new native CLI route. Its deterministic
full source ledger and separately reproduced ledger match.

The external original archive fixture is precisely the same 552098-byte
KBNHA251/KBQUAL01 source generated for native25, SHA256
911f116d08930f71e592a7e255aadf544f5c5e930f1d4122a4ec3406e561f382.
It is original Custom450 Go-reference historical source, explicitly
skip-PoW. The original archive-qualified new sibling row691 and original
old sibling row692 differ in block identity, body Merkle root and their
own ordinary signed transaction. Both accepted-past states are bound to
the same parent row688 and common 1164-record UTXO root and KIP21 declared/
qualified sequence for the bounded original sibling proof. Both separately
validated own signed transaction contexts are checked but not applied
as accepted past. No private keys, creation of transactions or signing.

The historical selected old 692→new691 switch preserves 233 of 234
selected chain rows. Actual relative UTXO operation removes10/adds4
back to common688, then removes4/adds10 to new691, net0/0. The selected
index separately replaces one tip forward/reverse mapping each, including
the prescribed highest-index operation. The exact old/new state identities
and original acceptance, diff, sequence, lane and branch proof receipts
and reference notification/subscriber projections are bound; no actual
notification dispatch. No current authority, full new header-validation
claim, physical lane tree write, current state import, mining or actual
sync. Six original fixed PoW failures remain explicitly an archive fact.

## Command and separate physical diagnostic

`--offline-acquire PREFIX ROSTER SHA offline-archive-reorg LOOKAHEAD_PIN ARCHIVE_FILE SHA`

Default mode is read-only. Explicit separate archive-only disk mode:
`initialize|stage|commit|reopen-old|reopen PATH --archive-reorg-diagnostic-only`.
PATH must be a separate existing private non-symlink temporary directory
under /tmp/blood-archive-reorg-<safe nonce>, never a live source or the
prior archive25 store.

The immutable old/new archive UTXO manifests deliberately differ even
with identical UTXO content. A single SHA-bound combined active marker
binds actual selected forward/reverse map objects, archive UTXO
manifest and exact prior opaque qualification/admissions, with an exact
old generation marker. Initial old archive image, separate inert staged
new manifest/map, then complete new atomic active marker. No separate
state-active pointer is allowed. The old sibling can still be recovered
as an immutable prior generation from the new active marker. Both active
and immutable old readbacks validate actual selected map and all 14
archival parent-delta outpoints. 64 state shards remain byte-identical.
The old/new same-root sibling identities cannot substitute one another.

Independent exact public-source oracle: verify_independent_reorg_math.py;
actual isolated native matrix: verify_independent_archive_reorg.py.
The physical cold test lives in the separate storage worker package.
See VERIFICATION.md for exact actual execution receipts. No external
P2P contact or live consensus/admission authority.
