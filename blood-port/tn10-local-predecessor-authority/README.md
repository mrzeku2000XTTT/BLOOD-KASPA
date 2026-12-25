# Genuine TN10 local predecessor authority, canonical ancestor index and current evidence gate

Blood 0.0.22; pinned Rusty Kaspa v2.3.0 commit
`2607c4629fe3eddad4e957247c6955358fc96e04`. New bounded composition
of **actual authenticated local genesis status**, exact canonical
current observed ancestry, genuine routed relay acquisition, immutable
partial numerical-window checkpoint, and actual genesis proof comparison.
Does not claim live current consensus, ledger advancement, full history,
current pruning adoption or recursive predecessor trust. No network.

## Genuine local status proof (genesis only)

`kaspa.tn10_local_authority.open_local(capture:
kaspa.checkpoint.Capture, expected_capture: [u8]) -> Result<LocalAuthority,Error>`.

The four actual responses are from the prior successful real combined
isolated official Rusty Kaspa v2.3.0 P2P→native Blood RPC reference
process, protocol v11, loopback-only, shared checkpoint was in memory,
successful process shutdown. Exact original receipt
`node-p2p-rpc-checkpoint-loopback/VERIFICATION.json` SHA-256
`ba3ce92b39cc5180e1a9863a71dd1d0dc6f0cabd4c8dd1d3853cb7cb98c4cbc1`.
Independently bind exact envelope bytes/ordered lengths with
`KBLSTA01` SHA-256 (locator, done, full genesis block, genesis body);
expected pin
`fff472c784e7e1c809d1d44651ab376f9133f9d394d5d547b3def31663fec8e4`.
An expected source pin must be genuinely independent; unkeyed digest
alone does not authenticate a peer or issuer. Existing actual
`kaspa.checkpoint.bootstrap` re-verifies the captured genesis exchange,
and its actual canonical image is re-opened via `from_image`. The
local checkpoint must be pristine (configured genesis as both trusted
genesis and evidence head, zero evidence generations/pairs and no
pending). Separately verify pinned Testnet10 `genesis_bootstrap`,
exact local empty UTXO commitment, zero local outputs/work/DAA/blue
score, selected chain and local pruning point equal known genesis:
- genesis ID
  `f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370`;
- empty local UTXO root
  `544eb3142c000f0ad2c76ac41f4222abbababed830eeafee4b6dc56b52d5cac0`.

**Only this exact configured locally verified genesis** is inserted into
the existing `kaspa.block_queue` private known-status table via
`note_trusted(.Body)`. Every other queried ID returns
MissingAuthenticatedStatus, even a genuinely proof-checked captured
header with true body Merkle root. No API accepts arbitrary caller-known
status, header proof, body receipt or status boolean to elevate that
table. No actual non-genesis queue insert or state application. This is
a sealed local evidence authority, not a live node's historical status
database or claim to network authentication. `local_status` and
`local_summary` read copies; the authority and queue remain private.

`attest_genesis_pruning(mut local, expected_proof)` builds the exact
canonical configured genesis singleton proof across all **251**
pinned TN10 levels, zero relay work and no extra DAA context, then
invokes actual prior `pruning-proof-authentication.authenticate_compare`
with the real Genesis anchors. Expected independent pinned genesis
proof seal
`f9d5a8fc97ba41b4f6c7b9bcc6e8bb179c89a5910f95e686ac59edafab12402e`.
Require genuine full policy/no lab projection, both exact seal pins,
genesis DAA audit flags, actual DefenderGenesis comparison reason and
import_allowed=false. No caller-supplied proof receipt used as
authority. The real genesis fallback comparison is **not** a claim of
superior new current history or adopted pruning point. Root status
remains genesis only; separate local pruning point is legitimate for
this local configured genesis state, not proof of current historical
processing pruning. Public `LocalSummary` reports whether this
actual proof comparison was internally established and denies adoption.

## Scalable canonical ancestor index

`prepare_index(local, bundle: VerifiedBundle, input: Vec<Input>,
expected_source)` binds an already actual fixed non-skip PoW checked
current source with exact independent KBTN1001 pin. No proof rerun.
Parse canonical direct parent IDs; include the one authenticated local
genesis as a distinct root plus explicit external direct frontier
stubs. Complete known direct topology, duplicate/forward/self refs
and field guards come from the actual immutable sources; no hidden
ancestor guesses, fabricated genesis links or inferred status.
Bit-packed inclusive observed direct closure, ≤512 known source
rows and ≤4096 total direct reference IDs. Exact complete
**direct graph rooted at sealed genesis** is structurally derivable
only if every direct parent is verified local genesis or an earlier
row whose entire direct graph is similarly closed. This is a graph
certificate, **not** consensus status promotion even if closed.
Separate rooted count and contiguous rooted-prefix count.

`indexed_row` returns exact raw direct IDs, strict **observed** known
ancestor count, each deduplicated unresolved external direct frontier
in raw lexical order, observed genesis path and rooted-complete flag.
`observed_ancestor` returning false means no observed direct path in
the supplied partial snapshot, **not** proved actual nonancestry
through missing history. `index_summary` gives exact external
frontier and rooted/observed counts. This adds root-bound closure and
status separation without redoing GHOSTDAG or mining. Higher/declared
pruning refs are separately kept by the actual prior scheduler.

## Actual relay/window/status composition (no false recursive trust)

`assess(local, bundle, input, acquisition:
kaspa.tn10_window_acquisition.Acquisition, expected_source,
expected_checkpoint, target_id) -> Result<GateReport,Error>`.

Consume the previous genuine opaque Acquisition, which itself uses
actual routed relay intake, independently committed expanded opaque
source bundle, exact history checkpoint, restart and scheduler
reveal. This module does **not** replicate its receive/restart
workflow or grant authority to a public receipt; call actual
`inspect` and check matching source/target/checkpoint pins, zero
uncommitted staged responses, actual fixed proof evidence and all
historical import/admission flags false. Obtain actual renewed opaque
Plan and Checkpoint, verify exact visible target row and source pin.
Build current canonical index; when all actual source rows visible,
its independent unresolved external direct frontier must agree
exactly with existing scheduler's propagated frontier. Partial
visibility remains scheduler's missing-local + external history.
No global status inferred from a complete relative topological queue.

- Actual direct parent IDs queried through **existing** block queue
  `dependencies`: independently compare exact missing header and
  body status IDs to private local status table queries. Actual
  selected-parent identity is obtained only when prior
  `local_numbers` derives a genuine conditional local merge
  context; it still needs authenticated local predecessor status.
  A visible, proof-checked, verified-response parent stays unknown
  locally until a real state/admission authority exists. Actual target
  header also remains unknown in local status table.
- Keep exact actual candidate declared pruning reference distinct from
  local genesis pruning; no arbitrary declared hash may become
  adopted current processing point.
- Invoke actual `tn10_numeric_window.bind_restarted_delivery` on
  exact Plan/Checkpoint with independently expected source/checkpoint
  pins. Prior genuine `import_delivered_cache` must return
  MissingAuthenticatedHistory. Invoke actual
  `tn10_window_checkpoint.assess_current_bridge` on the immutable
  checkpoint and internally genuine genesis proof comparison, and
  `attempt_current_import` must refuse MissingTrustedCurrentHistory.
  Even composed local proof/status + valid current PoW + routed
  response + restored numerical evidence cannot establish missing
  full predecessor history/cache/pruning adoption. No synthetic
  trust token or override.
- Return actual continuing Plan requests exactly, preserving missing
  direct and historical references. GateReport explicitly carries
  separate local status, graph evidence, window handoff, bridge,
  original/current source and target, all exact missing status
  headers/bodies, actual declared pruning status and both
  independent actual refusal results. Current predecessor,
  processing-pruning, DAA/PMT, IBD-body and live-admission flags
  remain false. No write or send capability.

Current post-Crescendo source excludes genesis itself and lacks
authenticated status/cache history. Even if an arbitrary future
source's direct connectivity were complete, this current diagnostic
does not recursively confer predecessor consensus. If its plan still
treats an explicit local-genesis reference as an absent direct stub,
frontier disagreement is conservatively refused rather than silently
rewriting an opaque plan.

## Independent actual evidence

VM validates actual captured genesis + image reopen and known Body
status, malformed re-pinned capture refusal and genuine current
one-header proof source/index (its real missing parent remains unknown).
Native additionally performs the full251-level actual configured
genesis proof comparison and genuinely routed/restarted acquisition
composition:

1. **Actual current row8 only** (prior independently pinned bundle
   89849b16…): row8 missing direct predecessor row7; no selected
   local context, local status missing, all history gates blocked.
2. Genuine original row7 response (prior actual public record
   reconstructed with pinned protoc, actual hash/root/fixed proof)
   staged on route400. Uncommitted stage cannot be assessed as
   revealed history. Independently committed [7,8] expansion
   8806138f… with exact previous checkpoint pin now reveals row7;
   row8 direct parent visible, no immediate missing direct, selected
   parent actual row7. Yet **both missing authenticated header and
   body statuses are still row7** in the existing local queue, despite
   real receipt/proof and restored numeric checkpoint. Observed
   direct ancestry count1, actual external frontier row6, no
   observed genesis path/root-closure. Continuation first direct
   request actual row6. Full history/cache and current pruning
   still refused.
3. Save exact independently checked prior recovery bytes, restart from
   genuine checkpoint and new route402 (old route6 reply denied),
   receive genuine actual row6 evidence then independently committed
   [6,7,8] expansion acd8ec23…. Exact source and target binds preserved.
   Current target row8 has two captured direct ancestors, neither
   authenticated local predecessor status. Row7 remains selected
   parent and missing authenticated header/body. Remaining direct
   unresolved frontier actual rows4 and5, corresponding continued
   canonical requests. Genuine local genesis/pruning proof remains
   identical, no complete historical DAA/PMT or current adoption.
   Actual checkpoint suffix length0→1→2, no numeric cache import.
   Wrong source/checkpoint pins and missing genesis proof rejected.
   Wrong genesis proof pin refused before actual canonical compare.

In all actual current headers declared pruning reference is
`640d362f902a8e47d751f41114261adf63347495ca829e9324a64de54d7177a5`,
not the authenticated local genesis. No current local status recorded
for that declared point, no processing pruning authority adopted.

**Full actual canonical source** 251 fixed-proof verified declared-target
headers from previous genuine public projection, no network. Independent
Python uses original canonical bytes, exact source commitment and set
ancestor closure with explicit genesis root (different representation
from Blood bitsets). Native compares full indexed-row transcript digest
and **63,001 observed known-source ancestry pairs**, including reflexive
identity, not actual complete network ancestry. All251 root-complete
count0, rooted-prefix0, observed genesis path0. Last source row250
observed all250 earlier rows, yet still five explicit unknown direct
frontiers. Mere quantity of locally known PoW headers does not
authenticate hidden roots. Exact indexed row digest
`91270341c3a2d9da3d2eb2b23f0f62e7145c72b2d601cec81fa7273f5780a126`;
full observed-pair digest
`a7b6d90451ce5496406db20e592a370acae4a4850a01bdb2ad196cff7951319a`.
Full source commitment f6ece4c1… and original source/receipt details
in source-receipt.json. Expanded public capture endpoint/time not
independently established; first five exactly match prior pinned
public capture. No new external access.

## Reproduction

```sh
python3 generate.py --check
ENGINE=vm bash run_tests.sh
ENGINE=native bash run_tests.sh
```

Official verified Blood0.0.22 / private verified Clang19.1.7 Linux
x86-64; source-only workspace staging from previous exact packages,
unchanged canonical codecs, actual block queue, actual acquisition
and numerical checkpoint. **2/2 VM and 4/4 native**, zero check/lint
findings, no failures/skips/refusals. VM actual local genesis/one-header
index only; native additionally genuine full-level pruning proof with
actual two routed expansions/receipt checkpoint restart, and actual251
ancestor index full observed-pair parity. No claim of monolithic VM
scale. Previous fixture helper functions reused exactly from
independently generated acquisition source; no prior module edits.

Explicitly not complete consensus: local status authority is exactly
configured TN10 genesis only; no live status database or authenticated
current historical DAG/frontier/DAA/PMT, current adopted processing
pruning point, full-level parent/proof of descendants, merge-depth,
UTXO/body/accepted-transaction state, chain admission, external network
or sends. No mining, signing, keys or funds. See source-receipt.json
for exact original reference/proof/checkpoint/fixture/source hashes.
