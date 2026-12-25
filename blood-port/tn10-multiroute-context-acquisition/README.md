# Multi-route context acquisition: nine genuine TN10 source headers

Blood 0.0.22, pinned Rusty Kaspa v2.3.0 commit
2607c4629fe3eddad4e957247c6955358fc96e04. Actual source-bound dependency
acquisition on existing combined Progress/Coordinator, dependency-context
driver and cross-catalogue persistence. **Offline reconstructed original
public block responses**, not observed peer traffic, live network sync,
adoption of the current pruning point, current block/body status or UTXO
acceptance.

## Reusable API, trust boundary and route handling

Namespace kaspa.tn10_multiroute.

- open_reference(bundle, rows, independently_expected_pin) requires
  opaque actual verified fixed-proof bundle, exact canonical rows and
  independent pin. The roster is only an available **header inventory**
  of public captured evidence. A reference/header is neither a delivered
  block nor a proven missing historical predecessor. A candidate cannot
  become visible simply because the inventory already contains it.
  A received response still requires actual body bytes and strict
  canonical identity, proof/root and route verification. Inventory may
  have up to512 rows; currently tested acquisition up to nine actual
  rows of this genuine source, and existing combined Progress cap32.
- bind_progress(root, reference, opaque_progress, expected_source,
  expected_checkpoint) verifies exact source/checkpoint, same clock as
  reference and unchanged canonical source rows contained in this
  independently committed inventory. Root is the earlier actual sealed
  TN10 genesis from kaspa.dependency_context.open_root, not a caller-
  supplied checkpoint hash. Every visible row is independently assessed
  through the existing dependency-context evaluator against actual
  verified bundle, selected target report reconciled with prior typed
  driver/coordinator. Derive union of all visible targets' exact missing
  direct/higher references and non-genesis declared pruning references.
  Only the actual genuine root could satisfy genesis; declared distant
  pruning points remain references, not adopted processing state.
- Each actual outstanding route slot from existing Progress carries
  original route order/ID/state, captured-header availability, whether
  primary target needs it, precise affected target roster, and whether
  it is the first awaiting response on its route. Unknown external
  references remain unresolved even if there are other known captured
  responses to process on distinct routes. No same-route response
  reordering; an uncaptured earlier response blocks later items on that
  same route. A captured header alone does not prove body availability.
  Current action chooses the first eligible captured awaiting direct
  dependency of primary target, or other verified visible target if
  necessary. Distinct route IDs may be processed independently.
  Transmission_allowed always false. No live sends or IBD body fetch.
- stage(mut session, exact_wire) requires the currently selected
  outstanding route and exact referenced block identity/canonical header
  equal to pinned inventory. Decodes the actual existing protobuf body
  envelope; then actual underlying Progress.receive performs both
  real strict relay and coordinator verification including fixed proof,
  bound body Merkle root and route state. Rebind actual progress and
  require exactly one known slot moved Awaiting→Staged, active canonical
  source/checkpoint unchanged, all other route states preserved, exactly
  one additional event and unchanged high-water. Unlike one-route
  dependency driver, more distinct route responses may be staged before
  a single independently pinned source expansion.
- expand(mut s, existing opaque Source, independently_expected_source,
  next_route) delegates to actual Progress.expand, binds exact new
  canonical source within the independent inventory, and verifies new
  roster differs by exactly staged block IDs and unchanged prior
  preimages. Can commit a partial staged batch even if other genuinely
  unresolved routes remain; existing expansion retires those old
  outstanding slots and regenerates fresh routes. Does not fill missing
  external parents or invent current cache/window/history authority.
  No state changes on failed source/route/identity/proof/expansion.
- retire uses actual prior route retirement; no pending staged reply
  may be lost and fresh route high-water is enforced. bind_recovered
  requires actual opaque cross-catalogue committed/recovered generation
  and exact independently expected generation, catalog, source and
  checkpoint pins. prepare_persistence delegates to prior typed driver
  and existing Progress disk Plan. Storage generation, actual isolated
  body state, route changes and evidence are authoritative only in their
  actual candidate scope. No new storage engine or admission writer.
- inspect returns opaque Session's diagnostic View; driver/progress
  accessors return copies of actual existing sealed state. All stored
  credentials private. KBMUXC01 independent aggregate closure commitment
  binds inventory+source+target, exact all-target context pins in source
  order, direct/higher/pruning unions and captured/uncaptured frontier.
  KBMUXP01 additionally binds actual checkpoint, event count, high-water,
  every route slot and exact staged/availability/primary/order/affected-
  targets witnesses. Phase pin changes as stage/retire/offer progresses;
  closure pin stays fixed until actual source expansion. All current
  historical/network/body/UTXO admission flags remain false.

The inherited verified source is current post-Crescendo capture only;
the bounded nonlinear genesis-rooted current-service checker cannot
substitute unavailable historical activation and processing-pruning
authority. Every actual target remains unrooted. Both same-source and
actual expanded candidate evidence are durable but not admitted.

## Independent original evidence and actual route transition

Exact first-nine reference canonical header pin:
ba6e3b3b5fd6a05dbc47dd19ed47302c7b833e0b94af97ef1167a039721cb371.
The prior storage extension's independently constructed original
public block-body protoc responses and 16 generation/catalogue
commitments are used verbatim. Source generator independently
recalculates canonical BLAKE2b identities and each source commitment,
walks every target's direct ancestry with sets (not Blood's prior
reverse/topological method), recomputes each exact target KBDCTX01
and aggregate KBMUXC01/KBMUXP01 with route expectations. All actual
captured full body wire SHA-256s checked against prior independently
generated storage fixture manifest; no changed nonces, source
transactions or invented past.

| Actual visible pool | Unique missing direct | Missing higher union | Missing direct in inventory | External direct outside inventory |
|---|---:|---:|---:|---:|
| [8] | 1 | 33 | 1 | 0 |
| [7,8] | 1 | 37 | 1 | 0 |
| [6,7,8] | 2 | 37 | 2 | 0 |
| [4,5,6,7,8] | 3 | 37 | 3 | 0 |
| [1,2,3,4,5,6,7,8] | 5 | 40 | 1 | 4 |
| [0,1,2,3,4,5,6,7,8] | 4 | 39 | 0 | 4 |

The flow expands row7 by route400; retires old 401 then receives
row6 on 402. Stages row4 route403 **and row5 route404** before a
single expansion into five visible rows; refused premature attempt
to expand with unstaged row5 leaves state unchanged. Stages row3
route405, row1 route406, row2 route407 before eight-row expansion.
At eight rows, four true external unknowns remain but genuine
inventory-known row0 is route411, so select only that actual response,
not unknown 408/409/410/412 or out-of-order same-route replies. Final
expansion commits nine rows, routes413–416 unresolved and no further
available captured responses. Last phase pin
d6e69833022f3b2be4568f03350decfcc045868b6e7b69f6fe1c79145856a0c5;
closure pin 82d371e838126c42fa710da86cbe5f224c7ff3cef126efb4ad21da1cb30f22fa.
No historical full context, current header admission, UTXO status,
external peer transmission or synthetic authority is inferred.

Source receipt includes exact independently expected pin for **every**
target closure and every staged route phase, not just terminal counts.
Storage fixture provenance:
../tn10-native-catalog-extension/fixture-manifest.json
SHA256 6a898795b4abde56d9e63880693a40c2b187a6ec9580961a11c7e5cae5ebc034.
Prior source helper uses pinned official protoc to reconstruct original
captured bodies, synthetic explicit routing envelopes only.

Reproduction:

    python3 generate.py --check
    BLOOD=/path/to/blood bash test.sh vm
    BLOOD=/path/to/blood bash test.sh native
    BLOOD=/path/to/blood bash test.sh privacy

VM genuine single-header case refuses unknown reference and nonexistent
body route; native lane uses actual nine-header reference and all sixteen
durable generation/phase contexts, real original routed body proofs,
actual multi-route stage/expand, exact durable plan and reopens after
later staged/committed phases. Four separate-package compiler denials
for reference pin mutation, Session view mutation, private action call,
and same-namespace different-package Session mutation.
Runner stages actual previous production sources unchanged, only
temporary byte-identical common-code manifest resolution. No live
network, key access, mining, nonce search, signing, transaction/funds
operation, or source edits outside this package.

Pinned source rules: [block relay response handling](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/flows/src/v10/blockrelay/handle_requests.rs),
[block relay flow](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/flows/src/v10/blockrelay/flow.rs),
[IBD proof](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/flows/src/ibd/proof.rs),
[pre-PoW contextual checks](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/header_processor/pre_pow_validation.rs).
This is not the full upstream IBD protocol or Rust executable differential.

Final verification: Blood VM **1/1**, native release **2/2**, checker
passed. Production/VM lint zero findings; native-only test setup has
one needless-clone advisory (the same exact tested fixture is retained,
not silently changed). Four intended external compiler refusals.
Native full sixteen-generation test completed with exact generation,
catalogue, checkpoint, every per-target closure/phase commitment and
recovery step matched. Raw public fixture and receipt each below
512 KiB; no compression/execution fallback needed.
