# Dependency-ready TN10 header acquisition/context driver

Blood 0.0.22, Rusty Kaspa pinned v2.3.0
2607c4629fe3eddad4e957247c6955358fc96e04. This is the executable
**offline route/expansion/restart bridge**, not another transport,
candidate database, context-only checklist or affirmative current
network admission result.

## Actual node path

Namespace kaspa.dependency_context.

- open_root requires actual configured TN10 verified-empty genesis and
  opaque FullWindowProof, independently expected genesis proof pin
  296c8de068f95c44c816db490ef0cccd3341aea6dee73a4c8a8c5c35f6163a71,
  and explicit same scenario clock used by the verified source.
  Calls the real nonlinear genesis-header authority; no externally
  constructed Root, empty arbitrary state or claimed authority can enter.
- evaluate_pool accepts opaque VerifiedBundle, all exact original
  canonical preimages, independent source pin and target ID. Uses the
  existing frontier scheduler, then walks just the target's actual
  direct-ancestor closure from the source's topological order.
  Reconcile the exact missing external direct frontier with both the
  actual prior scheduler and bundle context. Only configured genesis
  from the sealed Root may satisfy that exact external ID; no arbitrary
  anchor, cached claimed status or invisible higher reference. Separates
  unresolved direct dependencies from missing higher references and
  declared non-genesis pruning points (not adopted processing state).
- Derive topologically complete genesis-rooted subset inside the target
  closure, preserve verified input order, feed it to actual nonlinear
  header-context authority whenever nonempty. Rooted topology alone
  is not admission. A derived ordinary current service context would
  require the actual verifier to pass every canonical proof, levels,
  expected target/DAA/PMT/work/pruning/depth; no synthetic token issuer.
  Presently all actual captured ancestors are unrooted. **The previous
  VerifiedBundle accepts post-Crescendo only; a bounded 512-row
  nonlinear genesis-rooted current-service adapter cannot supply the
  millions of historical activation rows required for this capture.**
  Complete actual historical bridge/adopted pruning data and accepted
  predecessor/body/UTXO statuses remain explicit unresolved gates.
- KBDCTX01 commits exact source, target, real root context, ordered
  necessary local rows, rooted rows, exact sorted missing direct and
  higher IDs, non-genesis declared pruning references and independently
  verified nonlinear row count. Changing route IDs or staging a
  response does not change the source closure. New immutable source
  expansion does. All flags indicating live admission, past UTXO
  authority or authenticated predecessor body status remain false.
- bind_progress requires actual opaque durable Progress, independently
  expected source/checkpoint pins, the already real coordinator target
  row and write-blocked barriers, and exact shared frontier across
  acquisition and coordinator. bind_recovered also verifies the intended
  existing opaque Recovered generation/catalog hashes. View exposes the
  sealed result as read-only evidence, not an authority constructor.
- actual_route_action uses exact outstanding ordered route rows from
  the real combined state machine. Selects a route with required
  missing direct ancestry; if the route has earlier unrelated rows,
  preserve their strict order. When partially staged, complete that
  exact route's remaining replies before independently pinned expansion.
  No arbitrary route fabrication or reordering. All actions have
  transmission_allowed=false; external P2P and historical/body-fetch
  authorization are not implemented here. Missing higher/pruning
  references are explicit historical protocol gates, not incorrectly
  emitted as direct relay requests.
- receive applies actual exact original routed canonical block response
  through existing Progress's two opaque intake paths, rejecting
  wrong route/type/identity, requiring candidate proof/body-root bind.
  It changes the true staged event state, never the committed source or
  checkpoint. expand consumes actual independent opaque new Source,
  expected new source digest and fresh route; Progress performs actual
  coordinator body migration and exact acquisition checkpoint rebuild.
  No state changes on failed operation, including wrong expected source.
  retire invalidates old routes at a committed boundary only.
- prepare_persistence delegates to actual durable cross-catalog store
  plan, with expected old generation/catalog pins, prior immutable
  event prefix etc. Use the existing commit/reopen/recover API.
  External node entrypoint can combine these exact actions with its
  existing lifecycle and actual body offer; no duplicated storage.
  Session's Progress getter is a copy of the real opaque progress.
- Current progress source cap32, events64, earlier coordinator/relay
  byte limits unchanged. The whole-pool evaluator handles 251 real
  captured headers separately; no falsely scaling the durable progress
  store by labeling wider diagnostics as committed. No current body
  admission, new live writes, network transmission or actual funds.

## Actual independent evidence

Source SHA and all exact fixture receipts in source-receipt.json.
Independent Python walks actual original public projection's canonical
header hashes/direct sets and local ancestry in ordinary sets (not
Blood's reverse traversal), exact missing higher IDs and pruning
references, computes KBDCTX01 and all expected rows.

| Source / target | Required local rows | Missing direct | Missing higher | Non-genesis pruning refs |
|---|---:|---:|---:|---:|
| [8] / 8 | 1 | 1 | 33 | 1 |
| [7,8] / 8 | 2 | 1 | 37 | 1 |
| [6,7,8] / 8 | 3 | 2 | 37 | 1 |
| [2] / 2 | 1 | 2 | 35 | 1 |
| [0,1,2] / 2 | 3 | 4 | 36 | 1 |
| actual full251 / 250 | 251 | 5 | 41 | 1 |
| actual full251 / 2 | 3 | 4 | 36 | 1 |
| actual full251 / 0 | 1 | 3 | 35 | 1 |

All have zero genesis-rooted candidate rows; this is genuine missing
history, not a synthetic trust replacement. Actual row8 routed lifecycle
and multireply row2 fixture use exact previously verified original
canonical body wires, not DTOs or a fabricated fixture. Current Progress
events and source expansion are actual native Blood source operations.
End-to-end durability test compares exact existing independently
calculated generations/catalogues/checkpoints, stages→expands
row7 then row6, retires 401, rejects stale route 401, commits new
generation to real existing candidate store and reopens after each step.
Multi-reply route600 tests ordinal order, stages both real responses
before expansion, and renews exact routes601/602 without current status.

Reproduce:

    python3 materialize.py
    python3 generate.py --check
    BLOOD=/path/to/blood bash test.sh vm
    BLOOD=/path/to/blood bash test.sh native
    BLOOD=/path/to/blood bash test.sh privacy

Materializer restores only the exact original generated native fixture
bytes (bounded deterministic gzip/base64 ASCII, manifest and fixed raw
digest, no symlink/overwrite, no execution) on clean checkout. Native
runner automatically restores. VM executes genuine one-header pool and
actual initial combined progress, native covers full251 proof-bound
source and true routed persistence. Staging reuses exact production
package source unchanged and only temporary manifests unify byte-identical
standalone namespace copies. No external requests, PoW nonce search,
signing, payment, mining or public P2P undertaken.

Primary pinned sources underlying this composition:
[relay flow](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/flows/src/v10/blockrelay/flow.rs),
[relay response handling](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/flows/src/v10/blockrelay/handle_requests.rs),
[IBD proof](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/flows/src/ibd/proof.rs),
[pre-PoW rules](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/header_processor/pre_pow_validation.rs),
and [post-PoW rules](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/header_processor/post_pow_validation.rs).
This source-bound replay is deliberately not a claim of the complete
upstream relay/IBD behavior or a full Rust binary differential.

Final reproducible check: **VM 2/2, native release 5/5, check passed,
zero lint findings, five distinct intended compiler forgery refusals.**
Native test and script completed successfully after exact clean fixture
restore. No failed/skipped/refused legitimate test declarations.
