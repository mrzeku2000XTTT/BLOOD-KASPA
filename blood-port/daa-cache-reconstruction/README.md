# Bounded sampled DAA cache-miss reconstruction (Blood 0.0.22)

Offline, capability-free port of the selected-parent traversal in the
pinned v2.3.0 current 10-BPS sampled-window manager, without any intermediate
ancestor cache hits. The caller supplies explicitly linked, complete trusted
GHOSTDAG snapshots. This complements the separate parent-cache-hit
`daa-score-window` package and target arithmetic `daa-window`.

## Public API and semantics

`kaspa.daa_candidates.mainnet_reconstruct(steps: Vec<Snapshot>) -> Option<RebuiltWindow>`

`kaspa.daa_candidates.testnet10_reconstruct(steps: Vec<Snapshot>) -> Option<RebuiltWindow>`

Each snapshot gives the current block's authentic raw hash/work/blue score,
its authentic header DAA score, its selected parent's metadata and DAA score,
and all other merged blocks (blues and reds, excluding selected parent).

Snapshots begin with the block of interest, followed by its selected
parent, then that block's selected parent, and so on. Caller must obtain these
from the trusted actual consensus state. Each consumed link requires matching
identity, work, blue score and DAA score. Valid ordinary edges must have
strictly increasing current work and blue score over parent, with selected
parent greatest by (work, raw hash) among merge candidates. Repeated merged
IDs across processed steps, malformed metadata, wrong linkage/scoring, or
history exhaustion before a provable termination are rejected.

- Reused byte-identical `candidate.blood` accounts each supplied merge set
  using threshold max(0, current score−26,440), selected parent first then
  other merge members in descending work/raw-hash order, excluding non-DAA
  blocks from the sampling index, sampling every 40 DAA increments.
- Initial current mergeset always examines all rows for current non-DAA
  classification; only its current sample and non-DAA ID lists are returned.
  Subsequent processed ancestors examine the sampled list and stop pushing
  at the first sample that cannot fit the bounded window.
- Public APIs retain the largest **661** distinct (work,hash) entries;
  a sorted descending vector is an equivalent representation of the
  reference reverse heap for these operations. Before processing an ancestor
  mergeset, stop if its selected parent ranks below the least retained entry
  and the window is full. This is the pinned monotonic-work cutoff.
- Genesis selected parent is handled specially, returns an empty direct
  child window and marks genesis non-DAA in that case. Genesis reached as
  a later parent terminates the walk without adding genesis. Exact known
  genesis metadata and direct-child shape are required.
- Initial origin selected parent is rejected. Origin reached during an
  ancestor walk returns a usable window only when all 661 entries are filled;
  otherwise None (insufficient trusted data), matching the source's logic.
  The supplied origin link is a sentinel, not a normal merge candidate.
- Result returns expected current DAA score, current sample/non-DAA IDs,
  retained window in descending key order, explicit termination reason
  (`Genesis`, `FullAtOrigin`, or `WorkCutoff`), visited snapshots and
  processed merge-member count. The terminating ancestor may be visited but
  its merge set is unprocessed. An older unused input suffix is not examined
  and is not claimed valid. DAA scores at processed snapshots must match
  computed values; start's supplied DAA score is compared before success.

Explicit safety bounds: at most 32,768 supplied snapshots, 65,536 processed
merge records, 248 in each processed merge set including parent; limits
and strict metadata guards are package scope restrictions. Public methods
only use capacity 661. The private cap parameter additionally supports small
deterministic controls for checking termination logic. The routine refuses an
unavailable ancestor path, not guessing old data.

**Not complete consensus**: these summaries do not prove real DAG membership,
selected-parent ancestry or GHOSTDAG computation, block hash or header validity,
target or proof checks, DAA score provenance, pruning proofs, or complete
node operation. This module does not reconstruct ancestor/sampled metadata
from raw headers; it consumes explicitly supplied authenticated metadata.
Both public network wrappers use the current 10-BPS constants; historical
pre-Crescendo or transition window semantics are not inferred. Genesis-path
fixtures are isolated synthetic exercises of the pinned routine, not
historical replay. An intermediate cache hit path remains separate in
`daa-score-window`; this version intentionally does not use any during a walk.

## Pinned references

Rusty Kaspa v2.3.0 commit `2607c4629fe3eddad4e957247c6955358fc96e04`:
[build_block_window, push_mergeset, can_push and try_push](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/window.rs),
[sampled score arithmetic and threshold](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/difficulty.rs),
[GhostdagData descending/selected parent order](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/model/stores/ghostdag.rs),
[network parameters](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/params.rs),
[genesis identities](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/genesis.rs).

## Verification and reproduction

Independent Python heapq reference traverses synthetic linked metadata,
counts and samples eligible rows, and mirrors the work cutoff and bounded
heap. Tests compare exact window identity list and termination type/visited
and processed row counts, alongside root score/current candidate lists.
The full-size dense synthetic cases include one stale non-DAA member per
248-member mergeset, exercise real 661 cap, consume 108 snapshots (including
the terminal boundary), and end by work cutoff or full-at-origin.

Blood 0.0.22 (#22a8a91f, store vintage #97d9c993); native clang 19.1.7 x86-64
Linux. With the actual compiler's hard 64MiB VM test byte budget, both true
661-size stress tests initially refused execution due to that budget. We
therefore keep the exact full-size cases as an explicit native extension;
the default VM checks both termination paths with a private 7-sample control.
Public capacity remains exactly 661. VM did not establish actual full-size
performance; native execution did establish both full-size outputs.

```sh
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1
python3 generate.py --check
blood check
blood lint
blood test --engine vm
# For additional real-size tests, use a temporary package copy.
w=$(mktemp -d)
cp ./*.blood "$w"/
cp native_full_tests.blood.txt "$w"/native_full_tests.blood
(cd "$w" && blood check && blood lint && blood test --engine native --timeout 180)
```

Observed default VM:
```
fixtures match
ok: check
ok: 0 lint findings
ok listed=0 picked=11 executed=11 passed=11 failed=0 skipped=0 refused=0
```

Additional full-size native suite (same 11 plus two):
```
ok: check
ok: 0 lint findings
ok listed=0 picked=13 executed=13 passed=13 failed=0 skipped=0 refused=0
```

No compiled independent Rust oracle or actual chain reconstruction was
executed, no mining or network operation, and no changes to previous packages.
