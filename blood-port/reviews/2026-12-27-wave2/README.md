# Architect wave 2: verified archive consumers and opt-in TN14 evidence

Starting node main `e92799b88f240d2413a6d310ac3ae37d7d09b0a5` after the
full contributor review in PR #112. Six workers continued on distinct
actual implementations. The architect independently rebuilt the projects
below from pinned public source in fresh offline workspaces. No
contributor branch is merged wholesale; no active current state, public
peer, mainnet, mining, actual wallet, signing, or funds are involved.

## Stable v2.3.0 TN10 port (archived evidence only)

- **Archive chain reconciliation:** revalidated 5,000 original Custom450
  rows, six durable generations and 21 historical-to-active endpoint pairs
  with both removal/addition directions and page sizes5/128. All 252
  physical files match the independent archive oracle, including the active
  pointer; 108 typed negative conditions cover invalid generation and
  intermediate lineage corruption. The exact root repeated every result.
  This general read-side adapter supersedes the narrow same-root sibling
  reorg writer; not production consensus authority.
- **Actual archive selected-chain delta CLI:** three independent cold native
  processes replay all 5,000 rows and read the previously persisted joint
  store. 51 exact JSON replies (37 positive and 14 typed refusals), 210
  returned entries, seven native preflight refusals, exact same-root
  692→691 replacement. All 252 original files and three store copies
  unchanged. Stale cursor generation, wrong pin and corrupted intermediate
  lineage refuse. Root check/lint0, 2/2 VM and native, no public RPC.
- **Cold archived KIP21 proof:** actual native process reads persisted
  branch/lane/score metadata; 40 independent original-archive vectors (4
  members, 36 nonmembers) and 20 earlier-base rereads. Every canonical
  proof and original header sequence re-fold matches. Physical source
  images unchanged. Root check/lint0, VM1/1, native pure/writer/reader pass.
- **Offline archive node-query entrypoint:** actual native executable
  receives official KaspadRequest field1118 and emits field1119 exact
  protobuf bytes. Root independently reproduced 60 exact protoc-encoded
  request/reply cases and 15 no-output refusals, preserving the physical
  accepted images. Local stdin/stdout read-only scope, not a public RPC
  server or current node. Parent cold-proof stage and source digests verified.
- **Wallet generator fee budget:** reuses the previous SDK iterator and
  versioned mass estimator without changing original unsigned bytes. Root
  reproduced 7 VM and 11 native tests, zero lint, 33 previous +32 extra
  subprocess cases (27 real budget command requests), nine exact fee-floor
  successes and nine one-sompi underfloor refusals, all 3 archival unsigned
  drafts identical and four private authority probes fail closed. The only
  sanitized line is a local file path in an initial receipt-generation
  failure trace, not implementation or test data. Rust SDK not executed,
  no real funds or current transaction generation.
- **Header/body-to-sequence join:** 11VM/11native, 13 actual source blocks,
  11 original child commitments with six merges, verified typed transaction
  identity/version/lane and synthetic covenant v1 digest. No caller-supplied
  ordinal becomes accepted-past authority merely from content binding;
  that next composition requires actual sealed acceptance receipt. One
  preexisting lint advice, no new findings.
- **Original versioned diff reference recompile:** after restoring pinned
  Rust compiler 1.85.1, root executed the exact extracted original methods
  from five source files, all 11 original differential inputs; output
  bytes match the preceding oracle SHA256 83f7d9ddf19696cfa1bae22410ac2eeda3d675b707fe047d1ad4184e58c2a116.
  See `versioned-diff-rust-reference.json`. The actual Blood durable migration
  was already independently validated in wave 1; this adds reference
  execution, not complete upstream Rust node execution.

## Separate opt-in Testnet 14 prerelease scope

Two additive, disabled-by-default lab packages combine reviewed pieces of
Ivy's older branch, without changing stable TN10 source or node config.
Exact prerelease e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff only. Root freshly
reproduced 10/10 VM+native profile→v12 range dispatch and 20/20 VM+native
raw field25 canonical record evidence; check/lint0 for both. Agent separately
compiled original pinned P2P and wRPC conversion methods and actual Borsh
serializers (five synthetic records / ten wRPC binary payloads). Explicit
2MiB local cap, complete shape checks, range ordering and 99-message credit,
terminal evidence remains unauthenticated: no root coverage, import,
current state or actual TN14 network readiness. Stable TN10 never uses
these prerelease profiles, QuHash or v12 wire changes.

## Independent verification disclosure

Tests used public historical or synthetic data only; no protected current
history was invented. Counts above refer to fresh exact code verification,
not independent node completion percentage. No raw fixture images, compiler
cache, generated binary, private operator paths or runtime state published.
