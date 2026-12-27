# Joint cold archive header-readiness bind

This small Blood-only archive gate joins the original selected-parent,
ordered mergeset and pruning sample/pointed-history checks in a single
opaque result. It consumes the previously authenticated cold archived
physical state and only raw caller claims, never a previously returned
plain receipt/report. A claimed depth-eligible or fabricated pruning
point cannot make a candidate ready.

## Exact gate

join_archive_readiness first checks the bounded raw identity roster.
Every hash must have the exact width, merge roster must be nonempty, and
duplicate rosters are denied. The proposed active block must exactly
match the actual physical archive point, not an equal-state or stale
block.

It then executes the existing native original archive traversal:
selected parent, bounded actual nonselected antipast and authentic
ordered merge set from immutable canonical headers. It compares every
parent and mergeset identity against the claims. A selected parent
missing the exact prior state, or a merge source outside the active
archive root's DAG past, refuses even if the caller asserts otherwise.
A reduced, reordered, or forged merge set does not erase this check.

Only then does the gate compare the recomputed exact original
candidate header pruning point to the raw point claim. It re-runs
the previous verified native pruning sample-lineage/history transition
against the same cold context, compares its active identity and target
point to the actual candidate point, and requires a completed historical
prerequisite review (not a shallow deferral). Thus row211, which has
sufficient pruning depth but is not a sample, or same-score sibling205,
cannot replace original point206.

The opaque JoinedArchiveReadiness result cannot be externally mutated,
and a public JoinedReadinessReport is not a permit of that type.
External compile-denial probes verify sealed field-write refusal and
exact type mismatch for a plain report passed as a write permit.
All successful reports only say archival header prerequisites.
No own-candidate body is consumed by this gate, including for genuine
header660 and its known header-only sibling661. Every report explicitly
has candidate_body_authenticated=false, actual_status_written=false,
current_admission=false. Every request_joined_archive_write from even
the sealed result refuses. Old pruning marker is modeled by the
transition report, never observed live authority.

## Verification

Previous exact verified cold pruning-transition staged source/fixture
ledger is reused. Original Rusty Kaspa v2.3.0 pruning and traversal
methods from 2607c4629fe3eddad4e957247c6955358fc96e04 are pinned and the
already checked original Blood methods are composed. A separate
Python set/selected-chain oracle reconstructs the actual source
parent/mergeset, sample history and outcome. This pass does not
recompile original Rust methods. Actual native sealed writer re-creates
both independently verified archived images; fresh native cold reader
evaluates 34 source cases.

Three historical header-only passes (actual 660 and 661, with modeled
old genesis or already sample206). Thirty-one refusals cover malformed/
duplicate rosters, stale state, unknown candidate, fake selected
parent, reduced/reordered/forged merges, unavailable selected or merge
source state, false pruning points, false old/proposed histories and
shallow modeled-point deferrals. Native images remain byte-identical.
Check/lint zero, pure VM/native, sealed writer and separate cold reader
pass. Both external capability-minting compile probes refuse.

Use prior verified cold transition work directory, original
materialized archive source and pinned Rust source, Blood 0.0.22
with appropriate native LLVM/Clang, Python3 and Linux private user/
network/PID namespaces.

    python3 verify.py --prior /path/to/verified-transition-work \
      --work /new/private/work --source /path/to/materialized-source \
      --rust /path/to/pinned-rusty-kaspa --blood /path/to/blood \
      --receipt /path/to/report.json

Original public Custom450 is explicitly skip-PoW. This is not a live
Testnet-10 authenticity/admission/chain synchronization claim, an
actual block-body acceptance, a status database, or a point/state
writer. No public connection, funds, signing, keys, or mining.
