# Bound block admission subset review (v0.10)

This module joins two existing independently tested Blood packages against
**one canonical header and its own transaction body**: the anchored
TN10 contextual-header subset and full supported body isolation rules. It
is an offline immutable review, **not full block admission or a consensus
status transition**.

## Interfaces and trust boundary

- `check_bound_body(header,claimed_id,tx_preimages)` first recalculates the
  canonical header digest and compares the exact 32-byte claimed identity.
  It extracts the root from that verified header, then calls the actual
  body-isolation package with pinned TN10 defaults. The caller cannot supply
  an unrelated root or an override of consensus limits. Body output embeds
  the checked block ID, extracted header root, transaction count and actual
  body outcome. This diagnostic does not check header PoW or context.
- `review_tn10(header,claimed_id,tx_preimages,now_ms,anchor,previous,pruning)`
  requires the same identity gate, then performs the body check and calls
  `kaspa.header_pipeline.check_tn10` with the **same header and claim**.
  It uses the actual canonical header/declared-target PoW isolation and
  anchored contextual processing, without accepting a forged boolean,
  supplied candidate expectations, or a skip-PoW override. It reports
  both independently computed component outcomes when identity matches;
  diagnostic order is not the node's exact cross-stage first-error order.
  `review_preimage_tn10` additionally uses the existing strict canonical
  header preimage parser. Neither API is a P2P wire decoder.
- `IdentityFailure` stops before body/header review on malformed canonical
  header/identity width or mismatch. `Incomplete(Review)` means at least
  one actual implemented subset did not pass, including unavailable
  context. `PartialPass(Review)` requires both the actual header pipeline's
  `PartialPass` and body-isolation `Accepted`. It still means **only those
  implemented checks**, never final acceptance. The report values are
  diagnostics, not an authority/certificate or stored block state.
- The header pipeline's trusted anchor/cache and known predecessor contract
  remains exactly in force: a caller-authenticated common ancestor, all
  local predecessors and actual parent relationships, authenticated complete
  inherited caches, and current processing pruning point. Arbitrary
  missing history is not converted to a genesis or empty cache. Local
  predecessor limits remain 128 vertices including candidate and anchor;
  ordinary current TN10 scope begins at Crescendo activation with the
  narrow pinned direct-genesis arithmetic exception. No authenticated
  current network anchor or live peer is acquired by this module.
- The body package validates the same ordered canonical v0/v1 transaction
  preimages with exact full hashes, ordinary Merkle root, first/only
  coinbase, transaction isolation, mass dimensions and lane/gas bounds,
  duplicate transaction IDs, same-block double spends and chained outputs.
  Supported parser omits covenants and restricts 128 transactions,
  64 KiB per preimage, 1 MiB total canonical body bytes, and 4096 aggregate
  inputs (plus per-transaction parser bounds). These are local replay
  bounds, not the network's full supported domain. Storage mass at this
  stage is the *declared commitment*; no contextual recomputation is implied.

No mutation of a block store or status records occurs. A future contextual
stage must still establish that its transactions correspond to the same
header and ordered body bytes (by recomputing binding/identity, not trusting
an externally fabricated report).

## Evidence

The parent's immutable public TN10 same-block capture includes ten selected
**complete** header/body records. The independent Python fixture generator
reconstructs each actual header preimage and keyed BLAKE2b block ID, all
transaction full hashes, the exact ordered body Merkle root, and isolated
mass totals; compares against the checked-in original source, vectors and
public transaction digest witnesses; and independently recomputes each
fixed declared proof through the existing libnettle oracle. No external
request or nonce search. The ten complete public blocks contain 29
transactions. All ten genuinely pass candidate header identity, isolation
and declared-target proof, and the body package accepts all ten for the
supported domain, with exact independently predicted mass totals.

However, the supplied predecessor context in these public tests is exact
genesis only, not authenticated actual current-chain history. Every public
review returns **Incomplete**, with body accepted and underlying header
`ContextFailure(Unavailable(MissingParent))`. That is the expected fail-
closed outcome, not rejection of the otherwise independently validated
public isolated properties or proof of full consensus.

Further tests cover:
- swap two complete public valid bodies; wrong root rejected even though
  candidate identity and isolation proof still match;
- one predetermined canonical synthetic body payload change, independently
  recomputed changed Merkle root;
- edit the header itself with another actual body's root but retain its old
  claimed identity; identity fails first;
- stale/short identity, malformed/truncated header, absent body, malformed
  transaction, invalid header root width;
- a fixed synthetic current-anchor context and body both pass diagnostic
  subset checks, but the **single predefined nonce 0** does not satisfy the
  proof, so real composition refuses it. No other nonce is tried;
- internal classification branch truth table (constructed result enums,
  not a proof or public admission test) confirms only both actual passed
  component states can reach the explicitly partial label.

Sixteen distinct declarations passed in each Blood VM, native development
and native release lane, compiler check and lint clean. There is **no
positive full current real-header contextual admission fixture**, since the
complete authenticated historical DAG/window records are unavailable.
Classification-only testing does not fabricate one.

## Reproduce

```sh
python3 generate.py --check
export TMPDIR=/absolute/private/workspace-temp
bash test.sh
```

The runner creates a fresh source-only combined workspace and imports actual
existing dependency implementations. As in the preceding header pipeline,
the two earlier packages' compact target helpers are byte-identical;
`cmp` proves this before the staging runner uses one copy and changes only
the temporary DAA dependency manifest. Other original sources remain
unchanged. See VERIFICATION.md and fixture-manifest.json.

## Remaining full-consensus work

Full authenticated predecessor and cache acquisition, arbitrary pruned
frontiers and higher-level/indirect parents, expected pruning state,
bounded merge depth/finality, complete P2P and state persistence, body
validation in context, transaction versions/covenants throughout full
supported domain, contextual UTXO lookup and storage-mass recomputation,
maturity, fees/rewards/coinbase state, script and signature evaluation,
sequence locks and contextual commitment checks, virtual ordering, and
transactional status transitions. No live network, mining, keys, signing,
moving funds, or claim of a fully compatible running node.

Pinned Rusty Kaspa v2.3.0 commit
`2607c4629fe3eddad4e957247c6955358fc96e04`:
- `consensus/src/pipeline/body_processor/body_validation_in_isolation.rs`
  (body gates and actual header hash Merkle root);
- `consensus/src/pipeline/body_processor/processor.rs` (body-in-context and
  separate commit/status gates, deliberately not implemented here);
- `consensus/src/pipeline/header_processor/{pre_ghostdag_validation,pre_pow_validation,post_pow_validation}.rs`
  (referenced in underlying anchored header package).
