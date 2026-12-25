# Actual pruning point body/state authority (archive-only)

New bounded Blood-native composition of original Custom450 public archive
history and actual accepted-past UTXO state at a genuine non-genesis pruning
point. The archive explicitly sets **skip-PoW=true**. No actual network
consensus status, live pruning proof validation, new pruning snapshot import,
mining, signing, secrets or wallet/fund operations. The source's archive within
current code is real historical public fixture data; it is not live TN10 or
mainnet history.

## Pinned reference and prior verified evidence

Rusty Kaspa v2.3.0 commit `2607c4629fe3eddad4e957247c6955358fc96e04`.
Original `testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz`
SHA256 `b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970`.
Fixed Custom450 Devnet 1 BPS, K20, P450/F200 and original DAA/PMT/coinbase rules.

- `archive-pruning-finality-authority`: actual canonical retained 1,200-row
  independent source pin, full all-blue GHOSTDAG score/work/DAA recurrence,
  first direct parent ordering, exact header pruning histories and three
  non-genesis point advancements. Exact complete pointed history and
  threshold segment validation, explicit archived double-depth finality
  predicate, no body/state authority.
- `genesis-coinbase-archive-extended`: actual 211 fully verified coinbase-only
  source rows (own body reward, GHOSTDAG, DAA/PMT/work, original header PoW
  failures under skip-PoW, original sequence and UTXO commitments) from actual
  original configured Devnet genesis. Opaque `Prefix` carries complete
  computed accepted-past `Committed` states, not caller-provided rows.
- `archive-history-bridge`: actual full native 320 original chronological
  source rows, built from `archive-ordinary-replay-later` (including prior
  221 replay), canonical body identities, accepted-past roots and state,
  ordinary contextual source/child signatures/masses/fees/rewards, original
  sequence commitments and actual branch selection. Sealed `History` with
  full 321 original header/body records including genesis. It exposes typed
  materialized states for genesis and 211..320, not arbitrary earlier rows.
- `consensus/src/processes/pruning.rs`, `.../pruning_proof/apply.rs` and
  `consensus/src/pipeline/virtual_processor/{processor.rs,utxo_validation.rs}`:
  verify point history, chain segment, double-depth prefilter, then state
  commitment. This module *does not* run `apply_proof`, change status, apply
  persisted ancestor stores, or import consensus state. Actual MLS proof,
  independently authenticated current network status, complete PoW and clock
  context, trusted-data/UTXO stream, and active state adoption remain absent.

## API and exact scope

`kaspa.archive_pruning_body`:

1. `bind(headers,prefix,body)` requires opaque original 1,200-header
   `Authority`, sealed coinbase `Prefix` of exactly 211 rows and actual 321-row
   original `History`. Verifies every original body record's header id, blue
   score/work/DAA and direct parents exact order against independent main
   header authority; selected-parent identity exact. For all 211 known
   coinbase-only rows separately compares prefix frame identity, actual
   selected parent/score/work/DAA, actual known original fixed proof status,
   original UTXO and sequence roots, exact one canonical coinbase tx id, and
   absence of unvalidated ordinary transaction. No caller-supplied status
   table or UTXO assertions. The original genesis and 1..211 are classified
   `ExactArchiveCoinbaseBodyState`, rows212..320 are
   `ExactArchiveOrdinaryReplay`, rows321..1199 `HeaderOnly`, any other
   `Unknown`. These are source-specific **archive replay evidence**, not
   live `BlockStatus::is_valid()` or a full production-node validator. The
   local trusted header/source pool alone cannot mint body proof.
2. `assess(authority,synced,sink,history_oldest)` delegates to actual opaque
   verified pointed history. Constructs genuine archive-body visibility
   cutoff 321, source sink320, global local point genesis, singleton virtual
   POV. Uses actual prior double-depth finality prefilter; unlike pure
   header-only model, the local visible prefix here is explicitly
   body/state-replay-verified. It is still an archived fixture judgment, not
   a live virtual status claim. This guard can miss shallow (<2F) conflicts
   and is insufficient for adoption. Report clearly separates `status`,
   `last_known_body_point`, `snapshot_available`, `live_status_authenticated`
   and `network_adoption_allowed`. The latter two are **always false**.
3. `prepare_snapshot(authority,candidate)` requires same source pin and
   verified actual coinbase prefix state at the point; no finality prefilter
   violation. Candidate state and actual complete seqcommit threshold segment
   are verified again with prior opaque `History` and exact selected-parent
   roster. Every relevant segment row must be backed by actual coinbase
   body/state replay. The actual point commitment comes from previously
   computed `Prefix.committed_at` and is checked against exact original
   canonical `History` block UTXO/sequence roots. Reconstruct every typed
   UTXO from actual original accepted **selected parent's coinbase**, not
   competitor coinbases or the candidate's own current tx. Follow exact
   selected chain backwards; get each row from already sealed state and
   match raw original transaction ID/output script/amount/version/accepting
   DAA/coinbase flag. No covenants in supported original roster. Completeness
   by sealed state row count; independently rebuild full MuHash over all
   extracted typed rows and require exact state equality and exact original
   header commitment. `Snapshot` binds source, point, sink, header ID,
   UTXO/sequence roots, verified exact segment and all complete typed rows.
4. `summary`, `rows`, `committed` provide cloned original snapshot data;
   `request_network_adoption(snapshot)` always refuses
   `NetworkProofUnavailable`, separate private `NetworkAdoption` type never
   successfully issued. No on-disk state write or actual pruning operation.
   Separate compiler tests reject external Authority / Snapshot literal and
   same-namespace cross-package network adoption forgery.

## Actual original evidence

Using retained source sink1199, genuine point206 (`blue_score=204`) and
actual original pointed history `[0,206]`, derive original 68-row threshold
segment and exactly **198** complete accepted-past typed UTXOs. Independently
computed snapshot receipt SHA256 `KBPBOD01` + source pin + point/id/root/seq +
ordered length-delimited exact consensus UTXO serialization
`eca5602af0befccc9349998ade4edf9cd40c281ecede6bea53547a3fed8327ea`.

- Point206 header hash `7e8da42b8fc06848695a2146822144978af24edc3cbdc18554e58d9c60afd860`.
- Original committed MuHash root `1daf1e647c567efc8946989647ec121efa636710ab7bb94feba62efe844f35a1`.
- Original sequence root `50524b2ef3e631876d0e5a80d3071c58c96d43174affc86b697314f816255f31`.
- Actual local body-backed sink320, virtual FP119 and second-depth point0.
  For all three genuine candidate histories, latest body-backed point206
  passes the preliminary archived finality guard. **402 and 602 are verified
  header-only points and still refuse snapshot creation** (no native accepted
  state or complete body authorization for them). This demonstrates why
  a positive finality prefilter cannot substitute for proof/status/state
  validation. Missing intervening history rejects.

`generate.py --check` independently enumerates the original selected-chain
coinbase outputs and canonical receipt rows from the public source and prior
independent original coinbase receipts, compares prior count/root fields to
original canonical headers, derives finality chain from original selected
parents, pins prior source files, receipts and fixture digest. It does not
consume this module's execution output. Exact original rows are reused in
source-only temporary test workspace: no second 1.5MB fixture in checkpoint.
Native fixture materialized and validated via prior deterministic ASCII
checkpoint; body fixture functions are copied from the original checked
`archive-history-bridge/fixtures_tests.blood`. Only temporary manifests
normalize header/work and existing transaction package names, no previous
engine edits. No actual Rust binary differential or network proof import.

Reproduce offline with Blood0.0.22 and verified Clang/LLD19.1.7:

```sh
python generate.py --check
ENGINE=vm bash run_tests.sh
ENGINE=native bash run_tests.sh
ENGINE=privacy bash run_tests.sh
```

Verified: final VM1/1, native2/2 test declarations, both check and zero lint;
3/3 intended separate-package compiler denials; independent generator check
passed. Actual full native replay verified point206 snapshot and missing
body/state for points402/602. See `verification.log`.
