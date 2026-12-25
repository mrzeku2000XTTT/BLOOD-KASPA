# TN10: genuine first-child acquisition boundary and next pruning-proof request

Still Kaspa, not an alternate chain. The goal is the independent native Blood node. With the currently retained source evidence we **cannot admit an ordinary non-genesis TN10 block**. This package records why and implements the next request-planning step in the prior genuine native acquisition executable.

## Public read-only evidence

The official TN10 REST schema exposes GET /blocks/{id}, /blocks?lowHash=..., and /blocks-from-bluescore. The bounded observations in public-tn10-observation.json include one request per endpoint for the configured genesis, blue score 1, and lowHash=genesis. None returned a header/body (all timed out at the stated timeout); the prior package's independent genesis lookup returned HTTP 404. This is absence of obtainable evidence, **not proof of pruning or an exhaustive search of every archive**. The public DAG and node-information endpoints responded 200; they show v2.3.0 TN10 and a contemporary declared pruning point, not a consensus-authenticated checkpoint for Blood. Their reports are never used as authority for current state.

The pinned v2.3.0 official profile specifies TN10 historical 1 BPS, Crescendo at DAA 88,657,000, a 50,000,000,000-sompi pre-deflationary base subsidy and no skip-PoW. Current validator fixtures use the current version/10-BPS context, not that complete genesis-era historical execution; historical Devnet archives have different genesis, custom parameters and skip-PoW. None may substitute for TN10. A genuine first child must supply canonical historical header and body, hash/merkle/PoW, historical activation and consensus context, accepted-past state, plus authentic ancestry. No actual TN10 first child is asserted here.

## Native request planner

In the same hash-checked unified native node and the earlier locator integration, add:

    <node> --offline-acquire PREFIX ROSTER ROSTER_SHA proof-request-review LOCATOR_FILE SHA

This command derives one explicit request plan only, not a peer session. It loads the persisted exact startup View and actual configured-genesis local authority (genesis is the sole known body), reads the existing current verified roster, and uses the preceding real ordinary IBD session's locator parsing/local status lookup. The locator must reach NoShared; the first hash must match the actual persisted target and the last hash that target's declared pruning point. The target header is recovered from the actual persisted progress source; the canonical ID, fixed proof and release version are rechecked before choosing a request. Claimed cumulative work and score are **not authenticated historical consensus**, even when isolated PoW is valid.

The no-shared branch of pinned official `determine_ibd_type` requires a sufficiently newer blue score and strictly greater blue work than the headers selected tip; mature local consensus checks finality point recency and DAA progress. For our only authenticated tip, pruning/finality point and sink (configured genesis), derive these values from genuine bootstrap metadata, use current pinned TN10 profile for pruning depth/finality/block time and the exact roster's historical replay clock. Requiring both recency checks even if the upstream daemon might skip them immediately after creation is intentionally conservative: this lab records no authenticated consensus creation time. No unsupported leading/aligned catch-up path is inferred. If these checks succeed, encode the upstream field48 RequestPruningPointProof, **not** request execution. No authority for proof adoption, trusted history, UTXO import, current block admission or live sync is returned.

The verifier builds a normal isolated lifecycle, seeds an actual archived TN10 target and persists its matching bound body. It generates an explicit synthetic locator envelope using that exact archived target and its real declared pruning point (never calls it a captured peer response). Compare the actual command against the original Rust no-shared decision branch compiled unchanged with inert fixture services, and the original protobuf schema's exact field48 bytes. Negative mismatched point/sink, shared genesis, malformed wire and bad SHA must leave every durable file byte-identical. Test-only Rust is not linked into the Blood executable.

The next needed input is an actual authenticated non-genesis pruning proof response with canonical header history and complete independently checked trusted/UTXO state. No public P2P messages are sent by this package. Only use a genuine pinned archival proof when available or an explicitly scoped testnet-only acquisition with suitable infrastructure and isolation; current proof import remains blocked.

## Reproduce

Use Blood 0.0.22, native Clang, Rust compiler, protoc, and hydrated reference/fixture checkout (stable v2.3.0 commit 2607c4629fe3eddad4e957247c6955358fc96e04). With the already completed next-acquisition-integration source nearby:

    HYDRATED_SOURCE=/path/to/reviewed/source BLOOD=/path/to/blood RUSTC=/path/to/rustc ./test.sh

No REST request runs during tests; only the recorded observation is included. 
