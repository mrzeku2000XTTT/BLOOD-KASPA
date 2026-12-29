# Read-only append inspection — new source-only successor, v1

This independently authored source-only overlay starts from the durable public
archive-writer recovery draft PR #199 at `c753fc30390c2c12834bafcdae0bccbe40f1b2ad`.
It is **not** the missing private source68/source69, a recovery of their bytes,
or a runtime result. The previous 35 published files stay byte-for-byte
unchanged. Do not merge or activate this draft until the exact stage is
independently qualified and actual native verification is approved/completed.

Inspect an explicit before/pending pair using the same sealed archival Anchor,
the actual existing immutable owner and fully revalidated active generation.
Returns exactly one typed outcome or the owner's existing error:

- **Prepared:** active exactly matches before; exact pending manifest is the
  direct +1 append; referenced stage bytes are re-read and checked; existing
  prepare_append re-derives exact plan; immutable load replays full history
  including rollback history. Compare independently reopened active and repeat
  candidate load before return.
- **Published:** active exactly matches pending; exact prior is loaded twice,
  full immutable history and direct +1 transition are validated; fresh active
  is compared. A valid rollback is Conflict, not Published.
- **Conflict:** authenticated active is unrelated to the explicit pair, or
  pending is active but not the requested append (wrong prior or rollback).
  No arbitrary caller-directed orphan lookup.
- **Missing:** before is still the actual authenticated active; *exact pending
  manifest path* has two lstat NotFound observations with active read checks
  between/after them. Permission failures are Error.Path; existing old read
  failures, malformed present manifest, missing referenced stage and replay
  failures remain distinct owner Error results. In particular Error.Missing is
  not the typed Missing outcome.

No returned View, Plan, raw fixture, state, or write authority; no commit,
lock, repair, pointer write or retry. The function samples a private, quiescent
archive prefix and compares actual loaded bytes. It does not provide lock,
hostile rename/ABA, atomic snapshot, fsync/durability or current-state authority.
The guarded and unguarded *writer* profiles must remain separate. Readers do not
acquire the writer guard, and inspection is not permission to resume or commit.

Standalone only: adds the explicit mode `inspect-append` before the legacy
dispatch, using the original exact anchor inputs, strict lowercase 64-hex colon
64-hex pair and `--archive-skip-pow-only` flag. Output is metadata-only JSON
(scope, before, pending, status, archivalOnly true, current flags false).
Argument and existing owner-error handling remain unchanged. The peer119
profiles only add the shared library file, not new CLI or peer route.

The map derivation checks the four exact public prior ledger hashes, canonical
ordering, path collision and prior standalone CLI blob SHA; result digests
and cardinalities are in PROFILES.json. The full prior source-stage filesystem
bytes are not in this environment: **only map arithmetic is verified**.
compose_source.py is a proposed read-only exact byte verifier for an approved
later source-stage check; no target stage is materialized. Neither compose,
Blood compiler, VM nor native fixtures have been run. ACCEPTANCE.json lists
explicit proposed runtime cases derived from the old public oracle digests,
not a new receipt. Actual raw inputs, native toolchain, exact scoped runtime
requirements and full prior regression remain prerequisites.
