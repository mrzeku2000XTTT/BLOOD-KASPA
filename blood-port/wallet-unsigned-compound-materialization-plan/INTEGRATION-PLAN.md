# Future unsigned compound graph: ordered implementation and acceptance gates

Planning/source review only. No code changes, compiler, generated
transaction, transaction output, ID, signature, key, funds, database
mutation, peer or live authority. The desired artifact is a private,
fully unsigned and reproducibly reviewable **historical** dependency
graph; never a ready mempool entry or an accepted UTXO. All future test
cases in this plan are unrun. The actual prior original-only roster
native verification, the subsequent numeric schedule typecheck/prior
VM regressions, and the latest *unrun* exact numeric checker hardening
are distinct milestones, pinned in SOURCE-PINS.json.

## Gate 0: finish the precise existing schedule gate first

Apply and test the latest exact numeric checker delta (pinned in
SOURCE-PINS.json). The existing schedule source typechecks, but its new
native original-row5000 arithmetic test has not run. The correction
compares **every** numeric Relay field to the same shared existing
scheduler recomputation under sealed original order, integer rate and
cap, not just conservation. Run the actual two-order native test,
including balanced one-sompi fee tamper, contextual field tamper,
rate mismatch, wrong Bound, input order/stage/ordinal and insufficient
cap refusals. Do not proceed to materialization until this passes.
Keep the current plan private in the existing wallet owner, no new
external function/CLI just to satisfy lint.

## Gate 1: seal original archive selection AND watched output profile

Reuse existing owners, do not introduce another wallet/address manager:

- historical/replay.blood: existing opaque Bound and archive corpus;
  availability/availability.blood: opaque FullState,
  matches_archive_bound, prove_available in <=128 chunks,
  prove_presence. Existing wallet-plan/entry.blood rooted_archive
  and private archive_fixture supply the actual exact Custom450
  rows4996/5000. No general current anchor or caller-supplied source
  records. For a new explicit private constructor require that actual
  Custom450 fixture profile, not merely Devnet address prefix. If
  a profile check is needed, expose only a read-only corpus getter in
  existing historical owner; do not add an Anchor issuer or database.
- wallet-plan/selection.blood Eligible, key/key_bytes, existing watched
  original candidate filtering, candidate intake; compound_roster's
  sealed original ordered groups and exact order_audit. All source
  keys must be unique globally and rechecked against the same exact
  Anchor, not inferred from amount lists. No fallback watch drain,
  no arbitrary order substitution, no caller-added sources.
- wallet-plan/sweep.blood select_sweep has the established explicit
  watched change address check. Reuse that policy and
  wallet/wallet.blood script_for_address(.Devnet,address). The planned
  standard change output must specifically be version0, exactly 34
  bytes, OP_DATA_32 and OP_CHECKSIG; watch existence alone could admit
  the ECDSA/P2SH forms that share the address helper. No alternate
  payment recipient, payload, covenant, or signer. The initial
  materializer should be called inside the same private owner with
  the original Eligible, explicit ordered groups and the explicit
  watched change address in ONE original request. Derive/recheck the
  sealed roster there and retain the same opaque watch scope (or exact
  watch token pin); recheck each original row against that Eligible.
  The current roster alone does not retain the watch, so an unrelated
  new Eligible/watch must not attach a different change destination to
  an old roster. Bind the authorized explicit watch output and exact
  script before any dependency is created.
- Preserve archive Custom450 maturity and storage parameters from
  historical/replay.blood: MATURITY=200 and STORAGE_PARAM=10000,
  plus SDK Devnet watch maturity (100 coinbase/10 normal) where
  already used. Do NOT blindly call the TN10 context coinbase helper
  (1000 in txcontext/contextual.blood) for this archive. Reuse its
  sequence0 relative_finalized only on verified ORIGINAL DAA scores.
  All prospectively generated parents remain unaccepted; do not
  claim their consensus maturity or sequence contextual finality.

The typed bound schedule already holds exact original rows and intended
order, integer rate, fee cap. Recheck it against the selected original
archive and watched address at the materializer boundary. No detached
caller schedule or reconstructed public receipt is a source of authority.

## Gate 2: shared exact mass arithmetic before any graph construction

Reuse kaspa.wallet_relay_stage.plan_relay_sweep and its exact rate-0..1M
integer/standard SDK mass arithmetic (fixed Devnet surcharge0), not
the ordinary planner's alternate automatic exact-total fee basis.
The bounded original relay-only schedule already computes original
preliminary relay fees and final dust behavior. If final no-op occurs,
produce no graph and no fees paid; on any later error no partial result.

The existing generic mass.calculate is bounded128, as are ordinary
estimate_v0 and review_fixture_economics. Reuse existing mass owner
term/harmonic/saturating primitives through one *named* narrow
v0 one-output/plurality1 aggregate helper accepting <=446 and checked
nonzero values, rather than raising generic limits or copying another
consensus mass engine. Separate two concrete storage domains:
- SDK parameter 10^12 for exact unsigned-with-signature-allowance
  normalized mass. Recheck existing scheduler noncontextual mass,
  contextual storage, per-step fee, standard <=500000, dust, total.
- Original archival parameter 10000 for the serialized v0 storage
  commitment. Recompute exact harmonic difference for each step's
  real numeric inputs/output after checked conservation and exact
  script shape. Never insert SDK mass directly as historical serialized
  storage mass; zero and nonzero mass serialization differ.
  For <=128 compare against the preexisting generic mass.calculate
  in both concrete domains; retain its exact behavior and cap.

Historical finalization review_fixture_economics cannot be used as a
false proof for a pending parent: it proves real historical input
records through prove_available, and supports ordinary <=128 Draft.
Use original roster proofs for stage-zero source rows only. For later
stages use the private dependency descriptor and exact numeric effects,
with contextual acceptance explicitly *unverified*. This narrow
unsigned preflight does NOT assert script validity/signatures or that
an unsigned graph is an accepted/pending mempool transaction.

## Gate 3: extract shared dependency STRUCTURE, not a second mempool

rpc-admission/dependencies.blood already owns the exact outpoint
consumer index, duplicate ID/witness-variant checks, producer output
index bounds, self-cycle/repeated-edge handling, Kahn topology, global
input conflict detection, cascade and byte/count limits. Keep the
existing Graph API, stage/evaluate_fixture/remove behavior unchanged.
Its current Graph holds Draft/Candidate, and rpc-admission/rpc.blood
from_fields/from_canonical/encode_wire + mempool.prepare deliberately
cap128 and require the generic codec. They cannot represent the narrow
446-input node without weakening ordinary boundaries. Do NOT shoehorn a
compound parent into that Draft, Candidate, Fee rank, fixture Pool or
PSKB parser.

First refactor existing structural owner: extract its pure key/edge/
topology/conflict validation into a shared bounded structure review
that both the ordinary Graph and restricted archival graph can use.
Its input records are structural (derived canonical ID/full hash,
ordered input keys, output count, immutable byte length), and its
result is only dependency diagnostics with live_admission_allowed=false.
The existing ordinary stage must call the shared implementation and
pass all prior ordinary conflict/eviction/witness/path tests unchanged.
Keep canonical unsigned content validation in txcodec and explicit
archive source/dependency producer rules inside the same wallet owner,
not in a second consensus/mempool engine. Do not add a generalized
public caller-provided bounds/capability argument.

The compound graph additionally requires no unresolved dependency,
all original keys consumed exactly once, one consumer per intermediate
output0, and exact prior-stage producer ordinal/ordered input
consumption. Ordinary graph lexical Kahn order is for topology only;
it may reorder independent siblings compared with the original SDK
creation order. Preserve creation order separately from graph summary
(topological validity does not authorize a sibling reorder).

## Gate 4: future private materializer (no implementation in this plan)

After 0–3 pass, one private opt-in function in kaspa.wallet_plan may
materialize all steps into a local atomic, sealed unsigned graph.
It should use the existing shared txcodec narrow wrappers already
verified: archive_unsigned_relay_shape, archive_unsigned_relay_preimage
(full and ID mode), parse_archive_unsigned_relay, hash functions
archive_unsigned_relay_id and archive_unsigned_relay_full_hash. Never
treat these hash preimages as protobuf/wire. Keep the ordinary
from_fields/mempool/PSKB caps unchanged. No generic txid cap widening.

- Stage zero: exact re-proved original inputs in each pinned group.
- Later stage: references must resolve to exactly one *prior stage*
  earlier checked node's output index0 in original creation order,
  with private typed provenance of producer ordinal/ID, output amount,
  exact watched standard script. A distinct in-memory planned-parent
  descriptor (e.g. named private enum branch) is NOT kaspa.utxostate.Record,
  FullState, UtxoIndex, accepted diff, UTXO proof or RPC-ready Draft.
  The original SDK marks generated parents with UNACCEPTED_DAA_SCORE
  = u64::MAX, noncoinbase, no covenant. Preserve the semantic
  unaccepted status as a private descriptor tag, never map that sentinel
  to zero/real archive DAA, and never pass it to the historical record
  or relative-finality verifier. No conversion from that descriptor to
  availability's original record type. Later stage reported
  parent acceptance is false/unverified.
- Each future constructed Tx is v0, native subnet, no lock/gas/payload,
  empty witnesses, sequence0, sigops1, budget0, exactly one watched
  standard Schnorr output, no covenant, exact historical storage mass.
  Enforce the 446/24KiB profile and checked canonical roundtrip before
  entering any graph descriptor. Compute both independently domain-
  keyed ID and full hash. Original v0 ID excludes witness, sigops and
  mass; full hash includes them. Thus a changed mass with same ID is
  a full-hash variant, not a distinct safe producer.
- Reject produced ID duplication or collision with an existing original
  archive txid (not merely a selected source row: bounded existing
  full_rows/ID set can detect ambiguity). Query prove_presence for the
  prospective output0 collision diagnostic; only authenticated absence
  can establish no **existing** archive key collision. Absence is not
  permission to create/admit an original record. No insert, persist,
  mutate, or fake base proof. Never insert prospective output into
  existing root or compare a reconstructed new root.
- Validate all inputs/outputs and per-step fee/storage fields against
  the sealed schedule and dependency sources. Total original value
  minus aggregate fee must equal sole terminal numeric value; every
  nonterminal output0 used once, no final output consumed; no partial
  graph on late error. Bound <=20 steps, <=8192 original keys, <=19
  original groups, <=24KiB per canonical preimage; aggregate preimage
  bytes <=491520 under the narrower bounded mode, not a broadened
  generic Graph size. Strict check exact count/stages, no hidden inputs.
- Return only a private unsigned graph plus explicit false
  signatures_verified, live_admission_allowed, parent_acceptance,
  and future materialization/settlement authorization flags. No
  export/public route until fully verified with privacy probes and
  separate explicit work. No signing functionality.

This is a design of future source code, not a newly constructed
transaction or output. It creates no actual byte preimage or ID now.

## Gate 5: independent exact test fixture and rejection gates

Use existing original fixture pins and watch token; no new archival
corpus, no network, no wallet custody. Priority order of acceptance:
1. Real row5000 both ordered 447 subsets (already native source proof):
   original groups 446+1, planned final numeric stage count2. Three
   future unsigned nodes, exactly two dependency edges output0, original
   keys consumed447 and two intermediate references. Independent
   source schedule pins already exist; verify every canonical byte, ID,
   full hash, source order and fee/mass against a *separate* original-
   source-derived oracle before claiming graph success. For v0 blank
   witnesses and one P2PK output the full hash preimage length is
   114+53*n plus8 only if historical declared mass nonzero (446/1/2
   shape lengths 23752/167/220 with zero mass; expected total24139
   excluding optional mass bytes). ID preimage is 114+52*n. This
   arithmetic is not an existing materialized transaction receipt.
2. Real row4996/446 source-key order: one final node, no dependencies.
   Real row5000 raw-key 892/893 then 2048 and actual max eligible6611
   prefixes: test group rollover, short edge, many sibling producer
   ordering, final input count respectively2/3/5/15 and edges2/3/5/15.
   Pure 8192/8193 shape/cap checks only; no fabricated actual authority
   for >6611 from this row. Native rooted schedule/materialization on
   these larger sizes is future verification, not earlier success.
3. Independent oracle pinned original hashing/tx.rs and original
   generator/mass source: once the gate is actually implemented,
   regenerate literal bytes in a private fixture test from actual
   original selected records/known watched script and canonical prior
   parent IDs in stage creation order. No use of Blood's output as
   the expected oracle. Entire row/group/record digest -> schedule ->
   canonical fields -> both IDs -> dependency receipt chain exact.
   The present plan generates no canonical transaction, parent ID,
   output object, unsigned payload or witness.
4. Reject every invalid profile/authority/order/fee/mass/dependency
   case in TEST-MATRIX.json, including injected prospective records
   at u64::MAX sent to original verify_complete and conditional
   declared TN10 root. Such test-only descriptors are not original
   archive authority. Confirm original root/roster and any read-only
   archive files remain unchanged across success and late failures.
5. Ordinary existing wallet single/sweep/batch/decimal/change,
   wallet-file/PSKB, generic codec128, block-body/mempool/RPC ordinary
   graph tests, source and dependency privacy-probe checks all must
   pass before any integration. CLI read-only use later through
   existing rooted_archive only; no public wire entrypoint. A graph
   review ledger is not a PSKB version. Existing wallet-file packet,
   review and provenance owner bounds stay128; only after this private
   graph is verified may a separate explicit unsigned graph-file task
   extend format interoperability without weakening the existing parser.

No new source, output, transaction, signer, runtime, cache or authority
has been created by this plan.
