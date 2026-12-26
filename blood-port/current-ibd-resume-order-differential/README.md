# Current IBD resume and handoff ordering — source-only differential

Blood 0.0.22; Rusty Kaspa v2.3.0, exact pinned commit
`2607c4629fe3eddad4e957247c6955358fc96e04`.

This is a top-level **conditional** synchronization-flow port and an actual
sealed **missing-authority** handoff. It is not a live IBD implementation,
a proof comparator, a new consensus database, or an adoption token. The
original archive and current header capture supply actual canonical header
values and predecessor geometry only. Peer negotiation, local processing
status, timestamps/creation conditions, callback success/failure, and flags
in the differential are explicitly modeled. No public peer, networking,
mining, transaction signing, current state writes, broadcast, state discard,
or real database writes take place.

## Original differential (85/85)

Stage the original methods verbatim from pinned
[`protocol/flows/src/ibd/flow.rs`](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/flows/src/ibd/flow.rs):
`ibd`, `determine_ibd_type`, `ibd_with_headers_proof`,
`pruning_point_catchup`, `sync_new_utxo_set`,
`sync_missing_trusted_bodies` and the exact final status/relay-antipast
tail of `sync_headers`. Include original IbdType, negotiation output,
`BlockStatus::has_block_body`, and original pruning metadata getters
(default flag value true, absent missing-anticone list empty, transition
predicate). Compile with a small Rust std-only ready-async adapter
(`reference.rs`). No Cargo node or network. Canonical identities in the
scope are bound to actual source by the existing independent fixture and
prior native proof layer; the Rust comparisons use ordinal keys and
fixed 24-byte big-endian work. Adapted callbacks model success/failure,
not inner consensus validation or DB atomicity.

The independent Python oracle reconstructs the selected-parent chain from
1,200 genuine Custom450 original historical headers by maximum parent
work/hash. It also pins actual configured TN10 genesis and row31 of
the observed TN10 current capture of 32. The latter's declared pruning
point is absent, with **no** invented header for it. Its no-known-chain
cases explicitly model negotiation, including conditional successes or
failures of callbacks and a symbolic peer point, not an observed proof
or real consensus admission. Reference output exact 85/85 matches;
`gold.blood` is deterministically derived from the independent oracle,
verified in nine Blood tests exercising all 85 rows.

Key original behavior:
- Known selected-chain future: aligned Sync regardless of transitional
  flags; lagging only resumes if all UTXO/SMT/anticone status flags stable
  (last four pruning points); leading stable and body present chooses Sync,
  otherwise Catchup. Unknown point/finality conflict refuse.
- `has_block_body` is true for UTXO-valid, pending verification, and
  disqualified. It is not synonymous with a verified accepted-past state.
  The original `sync_headers` tail checks status presence (even invalid
  status satisfies this narrow check); upstream actual header validation
  remains mandatory and this is not a new acceptance condition.
- No-known case checks score at least selected-tip score + pruning depth
  and strictly greater work, plus exact finality/DAA recency boundaries.
  Actual capture32/genesis values use pinned TN10 P=1,080,000,
  target 100ms and finality duration 43,200,000ms. These are conditional
  proof-download branch inputs only, not a proof result.
- Aligned recovery: missing anticone bodies, clear missing list, missing
  SMT, missing UTXO, then headers; UTXO and SMT are independent
  progress markers. The intended invariant UTXO stable implies SMT
  stable is maintained by actual original store set/clear ordering.
  The raw diagnostic reproduces even inconsistent modeled flag states;
  `checked_resume` explicitly refuses them. It also bounds numeric
  work width, flag/status ranges, multiplication by three, and zero
  pruning or block time; it remains a pure conditional model, not a
  permit.
- Proof requires v11, new staging -> proof/trusted -> header workers,
  check claimed sink status -> relay antipast -> pruning consistency,
  timestamps and exact staged point match -> commit staging. Error
  before commit cancels staging; error after commit leaves a possibly
  incomplete SMT/UTXO state and is not rollback of staging. The original
  proof/trusted callback subsumes anticone bodies.
- Catchup: headers -> intrusive pruning update -> pruning-chain sanity
  -> anticone bodies -> SMT -> UTXO. The original later pruning itself
  happens only after virtual catches up. Intrusive-update success and
  later consistency failure are distinct.
- UTXO import: clear/mark invalid (modeled only, no deletion), import,
  stable marker, invoke index reset handlers, override notification.
  Then fetch missing selected-sink past bodies, relay past bodies
  including antipast, revalidate orphans and await virtual jobs.
  Individual orphan handling failures do not fail the IBD session.
  
The exact 85 scenarios cover defaults, all27 combinations of absent/
true/false recovery markers, all six body/status variants, unknown and
lagging skew, real sibling conflict, finality/DAA clock boundaries, v10
proof refusal, failures at every major callback, staged-point mismatch,
and nonfatal orphan failure. The original execution methods and model
do not validate cryptographic SMT data, UTXO import, trusted body state,
ordinary header processing, or atomic storage durability; those remain
separate prior layers.

## Actual rooted current missing-role handoff

`diagnose_current_resume(ImportPrerequisite)` consumes the opaque sealed
previous native prerequisite (actual configured genesis wire proof,
observed current32 fixed-target heads, exact reopened previous archival
recovery state). Returns a private-field CurrentResumeHandoff, no
permit issuer. `authorize_current_resume` always returns
MissingPriorAuthority. Public report preserves:
- genuine configured genesis proof251 levels;
- genuine current32 source and relay; 5 missing direct, 41 missing higher
  dependencies and 1 absent declared pruning point;
- prior original archive rev3 point402, position213, Position pending;
  this is not the current network;
- first missing role: AuthenticatedPredecessorAndPruning, then the
  conditional potential top-level proof/catchup continuation roles:
  authenticated negotiation/status, proof/catchup context, trusted
  headers/anticone, selected sink and relay antipast, point consistency
  and timestamps, authenticated header stage generation, complete SMT,
  rooted UTXO/virtual copy, stable markers/index reset, selected-sink
  bodies, relay past, virtual/orphans. Actual selected branch may reorder
  or skip some phases (e.g. aligned resumes recovery before headers);
  the pure differential gives exact branch-specific order, not universal
  sequencing. These are missing roles only, not authorization.
  
Actual ordinary current proof and trusted selected/DAA/PMT history, exact
local processed predecessor authority, genuine negotiated status, root
SMT and UTXO, contextual body and durable virtual state must be obtained
before promoting state. Header presence, fixed declared-target PoW,
remote declarations, and sealed archive history cannot substitute for
these. Genesis is authenticated only as configured genesis. The native
test separately invokes unadopted ordinary point role; both refuse.

## Evidence and reproduction

Compiled original Rust vs independent Python 85/85; Blood VM 9/9;
native 10/10 including actual previous 9-file rooted archival recovery,
actual 32-header fixed-target current capture, configured genesis proof;
check/lint0 and three distinct external compilation denials. All nine
original and nine copied prior recovery files remain byte-identical. No
new large store or full archived replay. Exact reference input/output
hashes are in RUST-REFERENCE.json, prior and staged pin ledgers alongside
source and test receipts. Use Blood0.0.22, compatible verified clang19,
actual previous position fixtures and exact previous recovery CLI lab,
workspace TMPDIR, and standalone verified rustc:

    RUSTC=/path/to/rustc python3 run_reference.py
    BLOOD=/path/to/blood python3 run_blood.py --engine vm
    BLOOD=/path/to/blood python3 run_blood.py --engine native --fixture /path/to/prior-position-input --recovery-lab /path/to/prior-recovery-lab
    BLOOD=/path/to/blood python3 run_blood.py --engine privacy

Only source code, small deterministically generated model cases and
receipts are included. No raw network capture, binary, opaque fixture
or private stores.
