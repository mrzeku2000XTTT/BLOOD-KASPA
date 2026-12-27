# Native original-only historical wallet source roster

This package is a tested integration of the original-only restricted
archival roster binder into the same existing native wallet owner.
It is not a compound transaction materializer, signing wallet,
accepted-state engine, live-network admission, or new RPC/CLI endpoint.
The implementation remains private in the existing wallet owner.

The exact prior sealed archive Bound is compared against the existing
FullState's complete opaque Anchor by reusing private archive_anchor and
same_anchor. Original eligible watched mature exact UTXO records are
proved in 128-key chunks with global key uniqueness; no caller-provided
record or provisional UTXO is admitted. The bounded narrow 446-key
source group path has no effect on the ordinary 128 input/output path.
The order audit SHA256 commits each original-only exact record in the
requested order, with positive count and group invariants. It is an audit
commitment, not a consensus root or a transaction/admission primitive.

## Actual tests

A fresh private source/DB with 69 exact original owner packages
(198 files) passed check wallet-plan and zero lint findings in both
wallet-plan and availability. The initial candidate correctly triggered
seven unwired-export warnings; the roster types, binder/inspectors
were made private instead of creating a new CLI route. Existing
availability predicate alone remains available to the internal dependency.

- New VM 2/2, native release 3/3: same-anchor metadata equality/refusal,
  global unique source partition and 128 proof boundary checks, actual
  independently pinned native historical row5000 source roster in
  two orders (447 exact original records each).
- Actual row5000 source scope has 6,611 eligible records. Smallest-first
  selected447 total741210222 sompi; raw-key order selected447 total
  13996623091658. Both rosters use groups446+1 and original authenticated
  proof chunks128+128+128+62+1; all whole, group, and chunk record audit
  commitments match independent original source pins. 894 ordered record
  comparisons, exact scope/root, wrong prior Bound, duplicate and missing
  source refusal all pass.
- Regressions in the same new owner: VM txcodec4/4 and body3/3
  (ordinary128, restricted446/447 and source-dedup); an actual existing
  ordinary archived unsigned single-selection native test 1/1 with
  original byte/hash, fee/mass and selected records unchanged.
- The availability metadata-copy controls do not construct a synthetic
  FullState or promote untrusted history. Native loop-unroll optimizer
  advisory is recorded separately from zero lint/test errors.

The exact final stage source inventory and all per-run native/VM/limit
receipts are included. Two prior uncompiled source-only proposals have
now been tested at this narrow gate. All old source files remain pinned.
No actual currencies, keys, signing, broadcast, current-network
authority, production state, provisional outputs or network access.

## Reproduce

Run stage.py PRIOR_SDK_CHANGE_OWNER_STAGE NEW_PRIVATE_WORKSPACE to stage
the exact existing local SDK-change wallet owner (source pins in
BASE-STAGED-SHA256.json) with the final small overlay; no duplicated
transaction runtime or state owner. The complete prior workspace is
retained separately; it must not be replaced with new corpus copies.
The exact tested staged bytes are in FINAL-STAGED-SHA256.json; the
static in-memory source-map reproduction matched all 198 files. Rebuild
using pinned Blood 0.0.22 and private DB, no cached verdicts, with:
BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1.
Run the exact commands from COMMANDS.json with the private DB/scratch.
For each native test use --release, appropriate timeout, and the
private DB and scratch. Do not publish archived private scratch/cache
or confuse source diagnostic SHA with any on-chain commitment.

This was a bounded compile/targeted native test, not full regression:
wallet-file was omitted from the minimal 69-package closure,
external privacy negative compile probes and all other existing CLI
cases were not run. No full compound amount-to-output schedule
materialization or provisional output admission is implemented. The
next necessary gate is internal typed schedule binding to the exact
proved original roster order; no new endpoint or live authority.
