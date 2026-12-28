# BK011 current owner audit — source only

Recorded by Ivy from the read-only owner-audit worker's direct source observations and explicitly relayed findings. This is not a worker-authored persisted receipt or a native test. Design main `5036c0e29b1b31fb8f00dfae172b32993593041c`; post-design main `22c457c23a99a016fb32549924676b7d46294217` (#165) changed only ARCHITECT.json, with no source overlap. Original Rust reference `2607c4629fe3eddad4e957247c6955358fc96e04`.

The owner-audit lane reported 55 exact remote paths read and Git blob SHA-1 recomputed from returned text. It also rehashed 96 prior packaged paths and five frozen ZIP/manifest pairs; all matched. The sorted compact identity roster was reported SHA-256 `18de21e497309f08aac00c6909fb372f58cc54849f3c69a6ad0cceb2b0c788b7`. The worker could not persist an artifact in the read-only environment. These are relayed source observations, not claims of runtime, an exhaustive hidden owner search, or an additional test pass.

## Existing owners and the missing seam

- `peer-ibd-session/session/session.blood` is an offline structural model (caller descriptive Boolean/body progression gates). #113 separately preserves 1025 ordinary, 1024 generic/antipast and cumulative 4096 header limits; it does not produce a current owner permit.
- #115/#119 archive locator/receiver uses historical LocalSource and ordinary archival header decode; actual past p206-to-high320 archived peer proof had 112 headers, five ACKs, and 108 relay bodies. Field 10→2 relay is not original ordinary body 58→57 or trusted route0 repair. Archive-only, current authority false.
- `archive-live-on-demand-peer/app/peer_view.blood` derives an immutable Custom450 historical view, with separate historical proof pointer/state reads; these are not a single atomic current generation lease or ABA guarantee. `on_demand.blood` handles 45/42 route0 and positive increasing field10→2 only; field58 is unsupported. The frozen #138/#143 staged caps (40-request cap, two slots, 13 accepts, 90s slot, 1170s owner, 2ms poll) and current merged narrower historical owner remain distinct; no production policy changes.
- Existing `archive-parallel-peer-scheduler/app/scheduler.blood` already owns private Pool/Ticket, routes 802..<834, one active per source, two source slots, cap16 retired/outstanding, 128 missing structural blocks, batch8, and one `Unavailable` interruption to missing suffix. Its historical evidence is not original current IBD or the missing conditional cross-task metadata seam. Do not rewrite scheduler or convert its Boolean outputs into permission.
- `stable-trusted-catchup-codec/codec.blood` already owns route0 field58/57, batch99, wire131072, 120s and max32 retry policy within its scoped historic model. It validates ordered source-bound payloads and strictly increasing local epoch retry of the whole immutable pending-shaped list, no task/marker/transport/current authority. `stable-trusted-catchup-owner-recheck-verified/bundle-durable/restore_review.blood` wraps it with before/after read-only historical phase3 p206/tip657 reopen, clone only after recheck; initial field51 full/header-only distinction and existing real historical header-only refusal do not authorize current trusted task submission. No duplicate codec or caps.
- Existing archive pruning bundle and recovery intentionally refuse current authority. Read-only selected-chain and raw supplied header joins are historical/model only. `current-ibd-resume-order-differential/resume.blood` cannot produce CurrentResumePermit. The current witness and private capture proposal do not expose a shared composable source-qualified graph/storage/capture owner. The architect's fresh GraphRunning, ordinary-header prospective owner and storage generation/point/history owner are in progress, not available as exact shared authority to this proposal.
- Original Rust has one actual IBD-running owner globally. Header-only and body-present statuses differ; original trusted anticone recovery replays whole persisted list, ordinary nonzero route body flow is distinct, and cancellation may not roll back already submitted consensus work. The two descriptive peer slots in the proposed pure seam model local independence only, not two concurrent authoritative IBD sessions.

## Selected substantive exact pins from owner audit

Paths below are repo-relative under `blood-port/`. Values are Git blobs (all returned file identities were recomputed by the read-only worker). These selected pins are not an exhaustive current owner proof:

| path | Git blob |
|---|---|
| peer-ibd-session/session/session.blood | 33374aafee412ee2007f0d1c651e73d754f870c8 |
| ordinary-ibd-native-integration/canonical-runtime.patch | 719135803fcedd4817dc798a4f21c45f7d5b6d07 |
| archive-source-locator-resume/negotiation.blood | 469c81d7ac99836169b3b1a1d2713660df71555f |
| archive-ordinary-native-peer/receiver.patch | b106c12469882352a41a75888e0b232fd75c7a49 |
| archive-live-on-demand-peer/app/peer_view.blood | b8b0121bfa7210742c6926d9ef59bab92a617e8a |
| archive-live-on-demand-peer/app/on_demand.blood | 1834808270c387a6eb28a792b1a4e52348418637 |
| archive-live-on-demand-peer/app/peer_service.blood | b3f87b03f9ea49f0082c60374c49701938374ea8 |
| archive-live-on-demand-peer/common/wire.blood | f3fc648f9d73d7761bc1741cf304f080cdc341dc |
| archive-parallel-peer-scheduler/app/scheduler.blood | 975a0c3565a3f67d09d9483990a6245757520f6b |
| stable-trusted-catchup-codec/codec.blood | d19719e1878750deaf8f26bb61ad89a8c23e998f |
| stable-trusted-catchup-owner-review/ordered.blood | f5346046cb43e89fc38c9dd1246d8b8c3a86f3c6 |
| stable-trusted-catchup-owner-recheck-verified/bundle-durable/restore_review.blood | e9f19286afc78a80bec9018024cf0cd678b6b87c |
| stable-trusted-catchup-owner-recheck-verified/catchup/header_body_barrier_tests.blood | fb72fd49aa19c1bfb014c68e5bedc8d292e176a6 |
| archive-pruning-bundle-durable/authority.blood | c3c4c8858b4e2c466354d7068aee91b51f2ffced |
| archive-pruning-bundle-durable/disk.blood | edc8f808ead778049e5386772c250d84fb895952 |
| archive-pruning-position-recovery/recovery.blood | e7fa78287318ff15fec39319500a449d12242b7e |
| archive-full-selected-chain-map/chain.blood | df5bf8e66d3be134334ef3affd5f3116ac429ff5 |
| archive-received-row211-cross-owner/coherent_header211.blood | 2c80288ff96a6b5e9d14b07a569b7a98b6dc85a3 |
| headers-selected-tip-graph-join-native-verified/overlay/supplied_hst_join.blood | 1908152e39362e98bf90f76d21bc08b103e979d3 |
| current-ibd-resume-order-differential/resume.blood | c85a9024c4e78959705cf3eb8a4fec01c60ad34a |
| capture-transport-private-meter-proposal/meter.blood.part | c868fdca4d7a998c8be00ce6ba6d1aa3a8e5149b |
| tn10-unified-running-witness-node/app/running_witness_service.blood | 390acf810d12b3a2381606cf0d9310b8152ff92e |

## Proposed boundary only

The source-only private `cap[]` seam compares descriptive peer/session incarnation, attempt, route/kind, owner generation/point/history/path and pending immutable whole roster. It never authenticates an actual stream, verifies a body, issues a task, grants a lease, clears a marker, sends bytes, advances storage, or permits current adoption. `retry_review` can only return `FreshOwnerLeaseRequired`; no actual retry or lease allocation, no new timeout or cap policy. Canonical future owner must privately bind negotiated stream, capture/transport and atomic generation+point+history+ordered pending/status owner, submit actual consensus tasks and revalidate pruning history before marker clear/commit. No input from this proposal can manufacture that authority.

All previous exact PR heads remain frozen (138 `40323ee047b85cd1c022eed0c49a545a8bbdb00d`, 143 `15b0559d9adaf61dab7cd998f84fc6442b7655fa`, 150 `e3a81fdc9756d629ba0a93268de85302fe7bdc2d`, 160 `d7bcb81856881c7f83bb68c3320802d13d849504`, 163 `7a755778fed4f17354d3fc52f7d23955cddaa55b`). No compiler, fixture, test, executable, download, socket, tool binary, current authority or new actual runtime evidence.
