# Genuine complete-state UTXO availability evidence

**Package:** `kaspa_utxo_availability_evidence`, namespace
`kaspa.utxo_availability`. New source-only offline module for Blood 0.0.22
and pinned Rusty Kaspa v2.3.0. Distinguishes exact produced-output signature
evidence from authenticated accepted-past UTXO membership/absence, with an
actual positive fixed archive state and current TN10 fail-closed admission
gates. No prior modules modified, real funds, signing, private keys,
network request, broadcast or production-node admission.

## Root authority and proof construction

A MuHash multiset commitment is **not a Merkle inclusion tree**. Knowing an
individual outpoint or an externally supplied complement accumulator is not
an authenticated membership proof for that state. This package accepts only
complete canonical row preimages under an opaque anchor created via the
actual prior typed evidence. No ability to specify arbitrary trusted root,
pass a fake "trusted" Boolean, choose an unverifiable complement product,
or assert unspentness based on a signature or produced output.

Two different anchor scopes:
- `ArchiveFixtureRoot`: only produced from the prior opaque
  `kaspa.historical_indexed.Bound` whose exact immutable Custom450 public
  fixture header identity and complete UTXO root were verified. This is
  genuine **fixture-root** authority, not live-network authority.
- `CurrentDeclaredRoot`: only produced for an actual captured consumer
  transaction through the immutable `kaspa.tn10_tx_evidence.Capture`
  report. The captured header declares the accepted-past UTXO commitment,
  but its expected-target/history/pruning/source-admission context and
  actual accepted-past state are still missing. A complete row-preimage
  witness matching this declared root can prove conditional content only;
  it never elevates to authenticated current membership.

`verify_complete(anchor,rows)` enforces full canonical preimage structure,
amount and script/covenant rules, unique exact transaction-ID/full-u32-index
keys, bounded 8,192 UTXO rows and 8 MiB encoded input, actual MuHash
field arithmetic, and exact original root equality. Archive anchors also
bind the known complete row count and source block identity. Store only the
resulting complete B-tree keyed by all 36 exact outpoint bytes, not a
truncated hash or linear scan. Optional covenant ID is committed exactly as
in the pinned UTXO preimage. Positive membership/absence proofs include
the original root and exact entry (including accepting DAA and coinbase
metadata) and are available **only** from the genuine archive fixture
scope. The content-status API makes conditional status explicit for other
roots. Batch availability is all-or-nothing: duplicate keys, absent entry,
empty/oversized input list, wrong anchor or untrusted scope are refused,
never fabricated.

An externally supplied full state can be checked against a genuine existing
opaque archive anchor (e.g. exact persistent restored records), and all
content is recomputed independently. A future actual externally
authenticated current accepted-past anchor must originate from its real
verified history/snapshot authority, not caller metadata. No such current
authority token is currently available; this module does not implement
a constructor for one or infer one from declared-root matching. A real-node
current complete state may exceed the current hard bound; unsupported
larger evidence fails closed rather than silently dropping rows.

## Actual verified archive membership and absence

Native source row **688**, authentic normalized Custom450 Go-reference
Devnet fixture (pinned current test format), complete 1,158 UTXOs, original
UTXO commitment
`499d9e1403bf7c5bd2c0a845283772543a64e501276735dbe374b4960ee7032c`.
The prior indexed archive binder verifies the actual block/body and
complete original root; this new module separately recomputes all canonical
row preimages/MuHash and builds the opaque full-state index.

The real archived row688 ordinal1 original signed spend
`60ff443389f809823f5fffe75d5c8c9fcd012f4ac8da0ccc476528aa26b4162b`
has an actual input record with 22,000,000,000 sompi, accepting DAA 686,
and original exact outpoint, script and coinbase flag. New
`prove_available` and `archive_own` verify its complete predecessor set
membership against the actual source root, cross-check exact consumed
record and real original digest with prior signed transaction validator,
and return fixture-authenticated evidence. Fee is the actual original
fee, not a live quote.

The same actual transaction's output index0 is **absent** from the
complete rooted source state (its own transaction has not been applied
yet). `prove_presence` independently proves this actual absence in that
fixture root, not arbitrary network-wide spentness. The native test rejects
duplicate-input and member+absent batch availability, a truncated complete
witness, and a mutated amount in a full-count witness whose MuHash no longer
matches. No new state mutation, signer or acceptance action is added.

## Actual current TN10 genuine signed multi-inputs still blocked

Use real pinned 251 fixed-original-nonce declared-target-PoW headers and exact
complete canonical body subset [21,26,27,30,37,62,65,99] from
`tn10-transaction-evidence`. Current rows 26 and 65 ordinal1 are distinct
genuine signed v0 two-input transactions with both actual produced outputs
and both original verified Schnorr signatures. Actual fee317600 each,
computed storage631/319 matches declared mass. But neither captured producer
record is authenticated as present and unspent in the consumer's accepted
past. The **actual required state roots** are:
- Captured row 26:
  `2fe1518e504dbfc4139a43ad2c8e82f7230361659442c5bb52a628ccd518d86f`.
- Captured row 65:
  `86527414230b0cb0017ad9786bcaddc2565b82f572604318a00932b5ffb63db6`.

`current_gate` recomputes actual producer/signature context, returns those
exact roots and both exact input outpoints for each original consumer,
and retains `actual_signatures_verified=2` and the real economics.
Authenticated membership and absence counts remain zero,
`authenticated_prestate_available=false`, `history_authenticated=false`,
coinbase maturity/sequence context false, wait
`MissingAuthenticatedAcceptedPast`, and **live_admission_allowed=false**.
An actual attempt to bind empty full-state rows against each original
declared root returns RootMismatch. An otherwise genuine archive FullState
cannot be plugged into a current transaction: WrongAnchor, no scope
cross-over. The partial captured row62 ordinal2 actual 88-input transaction
retains exactly one genuine known-input signature and 87 missing producer
outpoints, gate `MissingProducerOutputs`.

The native test also exercises the joined report adapter against genuine
`tn10_tx_evidence.diagnose` output:
`current_gate_from_report` can be composed with
`tn10_node_evidence.diagnose(...).transaction`, returning the same exact
root/outpoint wait. A report alone never manufactures an authority token or
positive membership. Use `current_gate` with opaque Capture where possible
to recompute source evidence. The node coordinator may compose this read-only
gate independently without a new admission/write path.

## Public API

`archive_anchor(Bound)`, `current_anchor(Capture,row,ordinal)`,
`anchor_scope`, `row`, `expected_root`;
`verify_complete(Anchor,rows)`, `from_archive(Bound)`,
`check_current_complete(Capture,row,ordinal,rows)`, `full_count/full_bytes/
full_rows/state_anchor`; `content_status`, `prove_presence`,
`prove_available`, `archive_own`; `current_gate` and
`current_gate_from_report`. FullState and Anchor fields are private.
Fixture availability and explicit conditional content status are not general
consensus, arbitrary private wallet availability, transaction creation,
current header admission, or node sync.

## Verification / reproducibility

Run `./test.sh --native` with the verified Blood 0.0.22 compiler, local
clang-19 and a workspace-backed temporary directory. The test runner
materializes the two exact earlier source-only checkpoints, this package's
compressed fixtures, rechecks independent expectations, stages actual
prior source-only dependencies (deduplicates byte-identical header files
in staged manifests only), then check/lint, VM, native. Final:
**zero lint findings, VM 2/2, native 4/4**, no failed/refused/skipped.
VM uses a public synthetic complete conditional root including covenant
preimage metadata, and tests no membership escalation plus incomplete,
duplicate, changed amount and malformed covenant rejection. Native adds
the genuine archive 1,158-row member/absence and actual original signed
spend proof and the genuine captured TN10 closed gate proof. An initial
native fixture used the reserved keyword `scope` as a function call;
it was renamed `anchor_scope`; initial refusal log retained and not
counted.

Actual public source fixture inputs are only those in the independently
verified earlier packages:
- `historical-indexed-state-replay/source-receipt.json`, SHA256
  `67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53`.
- `tn10-transaction-evidence/public-body-source.json`, SHA256
  `14ee3f2d5d64ebdab0d2a10c1ffc2b38e3eadcb6f1ed9f41e0c1b26e63cf3801`,
  and `source-receipt.json`, SHA256
  `c2b3ec3f8c4ff9859b320cc19c610d17fb1e5d5ac6795d50b709c58f16808dc8`.
- Pinned public archive original `goref_custom_pruning_depth` compressed
  source SHA256
  `b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970`.

For source-only distribution publish `checkpoints/` manifest and its two
ASCII base64 data chunks (<512 KiB each), `materialize.py`, other source,
test runner and logs, excluding duplicate materialized originals.
`source-receipt.json` original SHA256
`75ee2b14e83b4747f535c5042ed1b3f4285a67b3b61bd78e7d047fe27a4c95d6`,
native fixture source SHA256
`eca67db8bd1127cb6adfbbb5650ec8cbe20c2b198112fe37d7d4045688ab5244`.
Materializer verifies exact absent-only original paths, preserves matching
bytes, rejects mismatches and symlinks. Deterministic repack, independent
restore and refusal checks in `checkpoint-verification.log`.

Reference:
<https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/crypto/muhash/src/lib.rs>,
<https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/src/pipeline/virtual_processor/utxo_validation.rs>,
<https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/src/processes/transaction_validator/tx_validation_in_utxo_context.rs>.

### Explicit private-helper hardening

All nonpublic authority helpers now use explicit `priv fn` (public API
unchanged). Hardened production source SHA256
`a2dadb9d23b5cb2ff008e9e87c683c4341915c6a38414af76f40a42d9f99d89e`.
Independent caller compilation in
`mempool-validation/test.sh --probe-visibility` refused qualified private
current-anchor helper, attempted external Anchor/FullState constructors,
and their sealed field access. Reran exact check/lint, VM2/2 and native4/4
against the hardened dependencies; `visibility-reverification.log`.
Original fixture checkpoints unchanged. The public report adapter is
display/coordination only; because a standalone report is not an
authenticated Capture, never treat its claimed signature facts as an
authority token. Current authenticated-state/admission flags remain false.
