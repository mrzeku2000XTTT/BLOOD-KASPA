# Architect reconciliation: 111 Blood Kaspa PRs and three Secret PRs

**Source snapshot:** node main `22b2906cf8908b280af64f38af77d9c31dcde30d`
(tree `129fb11c69b4e8c65cbc5362198727c10d04ea4e`), Secret main
`c912cdf5cba37bb68d40e61d6af612155df3f1f2`, checked 27 Dec 2026 UTC.
113 node branches and 111 exact PR heads; four Secret branches and three
PR heads. 1,070 changed-file entries across 114 PRs were inventoried,
including duplicate/stacked paths across PRs, not 1,070 independent features.
Five node PRs are merged (#1/#3/#15/#110/#111); 106 remain open. Three
Secret prototype PRs remain open and form a dependent stack.

Six Astra 6.2 Ultra workers were confirmed active for this audit and
implementation pass. Three separately inspected every PR range against
main, existing ownership and sibling heads; three implemented missing
native wallet, consensus and persistence paths. The exact branch table,
per-PR head/base, changed paths/blob hashes, disposition and independently
executed test scope are in the JSON files here. All PR source was inventoried
and individually reconciled; **not all 114 PR test suites were independently
executed**. Prior test receipts are distinguished from these new runs.

## Findings

- #1/#3/#15 are already merged. #2 is 52 commits beyond Ivy's historical
  integration branch, not a patch safely applicable wholesale to main.
  Preserve selected-chain map/atomic state tests in the generalized engine.
- #5–8 are verified bounded preflight/adapter work, not genuine current
  pruning authority. #9/#10 and portability #22/#24 already reproduced
  42 VM and 42 native checks and eight isolated clients. #26 independently
  reproduced 2,000 gRPC comparisons across 400 streams/100 native launches.
  One consolidated actual native RPC handler integration is still needed,
  with these exact tests. #12's selected portable loader improvements are
  already integrated, and #110 subsequently verified the new pin fix.
- #19's ordinary Headers boundary 1,025+173 and 1,198 exact ID/root pairs
  passed independent VM/native review. The reported canonical native-node
  integration was not yet published as a sanitized source PR. Do not widen
  generic or antipast limits (1,024), bypass ACK/Done, or authorize current
  acceptance. Session cap remains 4,096.
- #20/#23 were independently reproduced, and the 65,536-budget coverage
  has been turned into a regression on the existing script-budget API.
  No duplicate budget implementation was added.
- All 37 six-file work-ahead packages #37–73 passed 129/129 VM and 129/129
  native-release tests with fresh per-package databases. Independent cross-
  package integration also passed 3 VM +3 native checks. Most are overlapping
  scalar/domain vectors or building blocks, not nodes. #55 corrects
  substring rejection ordering through the actual general interpreter;
  #64/#65/#69 are typed-composition candidates, not separate runtime owners.
- All 36 work-ahead packages #74–109 passed their submitted 118/118 VM and
  118/118 native suites. Additional actual checks identified two **real
  discrepancies**: #74 rejects Rust-compatible `testnet-+10`; #96 returns
  true/Some on arithmetic overflow while pinned Rust uses checked release
  arithmetic and main already has explicit overflow/None. #82 accepts
  inconsistent input count/bytes and should not be accepted as a complete
  typed codec. Keep these candidates out of stable admission code until
  corrected; retain useful differential cases. E.g. #27/#87 overlap, #28/#88
  and #25/#86/#100 overlap; no new micro-PR flood.
- Ivy's non-PR branch `818eb9649cc0dc71d8e9050e855743b766375039` has 1,212
  paths unique vs the earlier main, in 129 groups (323 Blood, 249 Python;
  124 readmes inspected). 2,566 exact common files and three changed same
  paths. It is older (41 commits ahead/98 behind the audit baseline), and
  includes separate Testnet-14 prerelease v12/QuHash and Testnet-10 work.
  Four pure QuHash packages passed 24/24 VM and native, lint 0 in a fresh
  isolated workspace (only root-only manifest toolchain metadata removed).
  A separate Astra worker then reproduced six additional prerelease packages
  (298 VM +298 native), and an opt-in composed v12 range dispatch
  (10/10 each), not an actual sync. Root independent review of that new
  composition is separate.
  Don't treat the branch's 26/100 or Ivy's earlier 35/100 as a verified
  rewrite fraction; don't merge the full divergent branch. No TN14
  component changes stable v2.3.0 Testnet-10 semantics.
- Secret #1→#2→#3 form a dependent stack; the latest hash-ledger review
  verified 58+104+111 reported ledger entries, 48 build-input hashes and
  all 16 public service dependency pins. Earlier 291-call native v3
  behavior was independently reproduced, but binary hash differed from
  its report. The harness points at an absent v3 review helper directory;
  use the exact pinned v2 helper blobs and a clean checkout. These fixed-
  slot prototypes do not yet wire authenticated HTTP/MCP tasks; no blind
  merge. Keep Secret separate from the node.

## Implementation brought forward by the architect

- Durable versioned UTXO-diff migration: 5 VM and 5 native, zero lint,
  194 native CLI invocations, 18 real process kills across every stable
  forward/inverse WAL write boundary, exact two independently reconstructed
  physical receipts reproduced byte-for-byte. Explicit incomplete-tail
  reconciliation; no production RocksDB migration.
- Qualified archival joint SMT/UTXO commit from row657 to row660: exact
  116,498/118,418-byte images; 1,096→1,102 UTXOs, 10→20 canonical physical
  SMT rows. Actual process kill after base publication and fresh reader /
  advance; independent complete Python replay agrees byte-for-byte. This
  is bounded original archive skip-PoW, not current chain authority.
- Watch-only UTXO iterator integrated into the actual unsigned planner:
  27 VM +27 native, 25 independent source-derived schedules and 805 polls;
  3 applicable VM and 7 native archive planner tests, 33 actual CLI checks
  including three canonical unsigned drafts; four authority probes denied.
  No wallet key, funds, broadcast or signing.
- Existing script-budget API regression from #20/#23: 25/25 VM and native
  with 17 added tests and 196,609 exact assertions, existing 8 tests intact.

- General interpreter substring rejection ordering from #55: actual
  contextual `execute_input` returns the original range/element/bounds
  reasons before the lab copy ceiling, without widening that ceiling.
  Independently reproduced 193 VM and 194 native full suite tests.
- Public typed P2SH template inspection combining #64/#65/#69/#72 through
  main parser: 3 VM +3 native tests, 22 actual CLI calls (5 positive, 17
  refusals), exact independent receipt. No script execution or signatures.

Root independently reran all six implementations from separate native
workspaces using Blood 0.0.22. All prior implementation modules remain
unchanged; source overlays are staged and pin their existing inputs.

## Next orders

- **Grok Build, BK-GROK-008:** deliver ONE integrated read-only GetBlock /
  DAA handler PR against the latest main; wire the reviewed #9/#10 portable
  paths and #26 independent encoded client through actual existing native
  service (not another server). Use this ledger to consolidate micro-PRs;
  fix/document #74/#96, reject count/bytes mismatch #82. Submit exact base,
  head, source pins, test evidence, and `ARCHITECT:REPORT`, then wait for
  architect review before any additional micro-PRs.
- **Ivy, BK-IVY-RECONCILE-001:** publish the already-reported sanitized
  ordinary scoped IBD native integration as one source PR against latest
  main, exact receipts, without blending generic limits or old TN14 code.
  The canonical 1025-only boundary and scope remain as above. Secret-IVY-004
  remains primary: actual authenticated local HTTP+MCP task operation,
  cross-workspace denial, durable exactly-once retry after crash before ACK.
  Architect's separate verifier worker owns the clean-checkout harness;
  Ivy owns the actual endpoint/task effect, not a duplicate verifier.

## Scope and review gates

Latest main at audit contained 5,127 tracked files, 1,901 `.blood` files
(1,727 distinct Git blobs), and 282 pinned upstream reference entries.
These counts never constitute a port percentage. Every merged feature is
reviewed against its exact head and test scope. No public peer connection,
current pruning authority, live block/state admission, wallet signing,
mining, or funds. Mainnet or Testnet-10 current synchronization remains
unverified. Rust is the independent compatibility reference, not the
engine shipped in Blood. The first Secret dApp remains separate.
