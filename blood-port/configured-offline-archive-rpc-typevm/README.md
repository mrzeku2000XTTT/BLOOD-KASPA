# Configured archival RPC: actual type/lint/VM-verified source correction

**Not a native runtime release.** The base is the exact configured 107-package proposal (SHA eaad842cffa2184c2798142e03cea18c5fbe054279d9a9e682671593b661dd8d). That rebase starts from the final configured daemon, preserves configured listener and recovery branches, and adds explicit offline read-only Custom450-222 fixture RPC command (not a live current route). The prior 105-package legacy stage cannot be used as the configured owner. This package contains only two corrected source files and exact final source hashes; neither existing current handler nor configured lifecycle source was replaced. PR125's separate row211 read bridge is not a new state authority here.

Fresh source-only stage materialized exactly 475 files (9,170,565 bytes). Real isolated Blood 0.0.22 compiler with a new private DB rejected one initially proposed archive-wrapper access error and later lint rejected two borrowed current Adapter moves. The correction:
- Transfer the sealed ReadSession once by explicit `move s` in the new archive wrapper and caller.
- Clone the borrowed Adapter only when constructing the new optional wrapper argument. Keep prior public wrapper signatures, existing `dispatch` and actual current service unchanged.

Final 475 staged hashes match original configured proposal except exactly the two corrected files. Actual measured results after correction:
- `check archive-fixture-front`, `check native-node`: both pass.
- Lint `archive-fixture-front`, `rpc-parity`, `qualified-index`, `native-node`, `dual`: zero findings each (all final source).
- VM selected pure new path/pin test: 1/1.
- VM existing configured port-pairs test: 1/1.

The native release build was attempted once in the same isolated scratch, then interrupted by the disk guard; **no native executable completed**. At 15.527s the process returned -9; rapid compiler cache growth overshot the requested 200MB scratch budget between polling samples, measured peak allocated scratch 250,003,456 bytes (including stage). Minimum measured shared free 1,586,704,384 bytes remained above the required floor. No deletion or retry. The guard's sampled allocation is NOT a hard quota. Future native verification needs a genuinely larger authorized disk reservation or enforced quota, not a retry at the same 200MB cap. The native fixture command, new configured listener runtime, full 29-case matrix and official wire comparisons remain unrun. Old preexisting verified binary cannot test this new command.

Use prior exact source-only rebase and materializer to construct one **fresh private source stage**, then source correction helper:
```sh
python -B apply_checkfix.py --private-stage EXACT_FRESH_PROPOSAL_STAGE --base-plan EXACT_CONFIGURED_PROPOSAL_JSON
```
The helper pins the full input plan and every staged source before replacing two files, then verifies final complete source hashes; helper was source-reviewed only, initial edits and final type/lint/VM were actually run directly and recorded. No compiler or runtime is invoked by helper. Do not apply over prior retained stages or current Git tree.

Measured check/lint/VM commands:
```sh
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
cd EXACT_CORRECTED_PRIVATE_STAGE
# Sequential in new user/network/PID namespace using ONE fresh workspace DB:
unshare --user --map-root-user --net --pid --fork --kill-child=KILL "$BLOOD" --db "$NEW_DB" check archive-fixture-front
unshare --user --map-root-user --net --pid --fork --kill-child=KILL "$BLOOD" --db "$NEW_DB" check native-node
for pkg in archive-fixture-front rpc-parity qualified-index native-node dual; do
  unshare --user --map-root-user --net --pid --fork --kill-child=KILL "$BLOOD" --db "$NEW_DB" lint "$pkg"
done
unshare --user --map-root-user --net --pid --fork --kill-child=KILL "$BLOOD" --db "$NEW_DB" test archive-fixture-front --engine vm -k 'vm explicit archive directory normalization and strict scoped pin' --timeout 180
unshare --user --map-root-user --net --pid --fork --kill-child=KILL "$BLOOD" --db "$NEW_DB" test dual --engine vm -k 'configured service port pairs' --timeout 180
```
No public peers, current admission, live authority, user-state mutation, signing or funds. Future full native check/actual isolated socket and file-command verification requires adequate storage; do not count typecheck/VM as native functioning.
