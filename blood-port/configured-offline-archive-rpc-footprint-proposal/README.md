# Source-only native build footprint and archive-command verification plan

**Do not resume the stopped build or start another compiler under the same cap.** This is read-only analysis of the already type/lint/VM-checked PR125 configured archival RPC correction (exact 475-file final stage ledger SHA 2b6501d23f4540f5f3ed2e6e47d2515734879ec900943fe275e174f2add857ab). No compile/cache/stage created; no original source file removed or changed. The artifact only records exact source projections for a separately authorized adequately provisioned future pass.

## Observed footprint and why this is not a linker-flag fix

Stopped release scratch actually reached 250,003,456 allocated bytes before an executable completed. Retained DB ~227MiB, of which k2-cache ~191MiB (build subtree ~152MiB); native object cache only ~7.1MiB at stop. The sampled guard exceeded 200MB in one rapid cache burst. No original content was deleted. Compiler's released Blood 0.0.22 docs describe `build --dev`, `--emit staticlib` and `cache prune`, but do not establish a hard cache budget or a stable cross-library Blood internal ABI for sealed ReadSession. Do not use pruning, arbitrary undocumented flags, split staticlibs/FFI, or dev output as a claimed release cure. A separate actual native pass requires larger scratch authorization or a genuine quota, with storage overhead reserved and no retry/deletion of current partial cache. At least 250MB was already consumed before link, so exact needed peak is unknown.

## 1. Smallest driver for the new archive command, not a daemon substitute

Dependency closure recomputed from actual corrected 107-package manifest graph and exact nested package ownership. Source refs and package manifests are identical to the final checked configured proposal.

| Scope | Transitive packages | Existing Blood files | Existing input bytes |
|---|---:|---:|---:|
| Actual unified native entry | 106 | 453 | 8,723,433 |
| Offline archive fixture command | 65 | 207 | 1,826,498 |
| Native-only dependencies | 41 | 246 | 6,896,935 |

Archive command closure has no HTTP/TLS or actual grpc network package, no .Net capability in its manifests, no external source path or test-dependency alias. It uses existing pure `kaspa_grpc_record`, not networking. It still includes canonical genesis RPC parity/Reply/typed state dependencies because the scoped dispatcher is a single existing owner, not a duplicated implementation.

The existing verified native archive path was the chain-v2 `receipt-qualified-chain-v2-rpc` stage with `rpc-parity/local_dispatch.blood` entry `kaspa.rpc_parity.main`. Its independently rerun 34-process official-schema oracle and exact writer are the reference, not proof of this new command. Do **not** alter that frozen stage or prior configured daemon. Avoid adding the new front as a dependency from rpc-parity (would cycle). Instead add one tiny test-only entry in the existing new leaf's namespace, in a future *separate private test stage*, using 65 closure packages and exactly the checked command/corrected dispatcher. No production server, state owner or second authority:

```blood
namespace kaspa.archive_fixture_rpc
pub fn artifact_test_main()->u8{provide {std.sys.Host}{command()}}
```

`proposal/SEGMENTATION.json` contains all 210 future test stage hashes (207 exact original .blood files + LICENSE + smaller workspace + one new entry), total 1,828,764 bytes. Source-only script plan_segments.py verified this in memory against all 475 corrected file hashes; no stage materialized, no execution. This source closure could reduce compiler front load ~79% compared to full entry by bytes; DB size scaling is unknown. It must never be described as verifying the actual unified daemon. Keep all live and configured methods unchanged in the real native owner.

Future when root explicitly authorizes storage:
```sh
python -B make_test_driver_stage.py --corrected-stage EXACT_CORRECTED_STAGE \
  --final-manifest EXACT_FINAL_STAGE_SHA256 --out FRESH_PRIVATE_TEST_STAGE
# STOP if disk reservation is inadequate; do not reuse another workspace DB.
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
cd FRESH_PRIVATE_TEST_STAGE
unshare --user --map-root-user --net --pid --fork --kill-child=KILL \
  "$BLOOD" --db "$NEW_TEST_DB" check archive-fixture-front
unshare --user --map-root-user --net --pid --fork --kill-child=KILL \
  "$BLOOD" --db "$NEW_TEST_DB" build kaspa.archive_fixture_rpc.artifact_test_main --release -o "$NEW_EXE"
```
The future-only materializer checks complete input stage and exact output closure before copying; it has not been executed.

### Actual official-schema native fixture test procedure for that driver (unrun)

Reuse exact previously independently verified writer SHA 12e3d630002e455b11b1dfdbaa7bfd6d806cbcfc299f50f5633fe961197b6ccb, and public `receipt-qualified-chain-v2-rpc/verify_chain_v2_rpc.py` + its pinned original reward/RPC schema oracle. Change only the invocation for archived requests:
- Original `[exe,path,request_file]` becomes `[exe,"--offline-archive-fixture-rpc",private_base,path[len(PREFIX):],request_file,"--custom450-222-only"]` for exact private archive prefix + 64 lowercase hex pin.
- For six original current-route batches run the same new command with literal normal current RPC route as pin and assert explicit `archive read identity` refusal, zero stdout, unchanged files. These are **six scope refusals**, not verification of current RPC parity. Original 42 current exact replies must be re-tested later through the real configured native listener of the actual combined executable, not this driver or a retained old binary.
- Preserve the prior independent writer transitions 220→222→221, 120 original successful v2 NONE response paths, 60 scope refusal paths, 57 original optional header groups, 64 confirmation trims, 99 removed hash instances; prior 12 reward/color replies, default/richer/unknown typed errors, stale equal-root sibling, malformed late batch no partial stdout. Compare independent official schema bytes and unchanged original three private archive files. Expectations remain original source-derived, never output snapshots from candidate.
- Extra front-specific args/control tests: missing dir/pin/request/marker, wrong/extra marker, 63/65/uppercase/current route pin, malformed traversing directory, explicit absolute vs relative normalized private directory, final-file symlink/FIFO, bad file and stale pin; duplicate IDs, 17 frames, 4097-byte message/oversized aggregate; valid early + fatal late record yields no stdout. This is local fixture input only, not a hostile symlink-ancestor/multiwriter sandbox. No source/current DB writes or listener use.
- Later actual combined executable must re-run the configured service's existing verified `tn10-configured-loopback-node/verify.py` (fixed/ephemeral v10/v11, 12 preflight refusals, occupied port, killed/recover, source-bound 65 original replies) and legacy loopback verifier, plus the new explicit command. No prior binary is substituted.

## 2. Concrete eventual whole-native working-set reduction: remove dead compiled fixture input in a NEW stage only

Largest native-only sources are HTTP (~2.79MB, required by real configured transport), query package (~1.99MB), TLS (~650KB), and grpc (~444KB). Do not arbitrarily strip required network modules or widen consensus privileges.

One source-specific nonalgorithm optimization is available. The current actual native `query/full_fixture.blood` is 1,937,237 bytes from its original full historical query fixture generator. It has 18 function definitions. Across the exact 475-file combined stage, the only lexical cross-file references in the owning namespace (and fully-qualified references elsewhere) are `triple678()` and `triple678_pin()` in `query/recovery.blood::recovery_sources`. Their exact retained namespace+tail is 21,677 bytes, SHA ced296d4f1f1d6b2dcacad486225459f258b43c707eb67d2b3d1c21576c49f90, calling retained `input/unhex` helpers from small_fixture. Neither references the 16 removed-in-projection functions. The older full query CLI really calls `full_inputs/full_pin`; retain its original full source fixture and full query test workspace verbatim. The current native stage has no standalone query CLI entry. The actual archived index's 607KB 222-row `qualified-index/fixtures.blood` is **required** by the explicit archive command; do not trim or externalize it on performance assumption.

Future separate immutable **native build-only source projection** after old exact ledger verification, before building/caching: use exact retained tail at `proposal/retained-query-fixture.blood.proposal` in the *new* stage's query/full_fixture.blood path. Retain original full query source file, generator, prior stage and tests unchanged; do not delete any existing content. The old 475-file stage remains the reference and preserved. Derive a new precise source ledger; projected source input drops 1,915,560 bytes (~22% of current main source dependency bytes). This is a lexical source reachability audit only, **not** compiler call-graph or runtime proof that all behavior survives or that cache fits. There is no source mutation or compile now. If approved later with adequate storage, first prove check/lint/native; re-run one8/pair78/triple678 pin and original fixed-source recovery/restart, old standalone query full fixture test independently, legacy fixed+configured native lifecycle, exact previous current RPC, and all offline archive command controls. If any function signature, proof, file, or bytes differ, refuse adoption. Cache/memory reductions need actual measurement and adequate quota, no promise currently.

Longer-term avoid embedding the 222-row fixture by providing a bounded, externally stored exact source transcript through the existing sealed archive owner only after explicit authenticated source/header/body/merkle rules and byte-for-byte reproduction. That is a storage and consensus boundary change, not a compiler workaround, and not part of this task. Main executable remaining one native Blood daemon cannot be proven with a separate helper, FFI library, or older binary.
