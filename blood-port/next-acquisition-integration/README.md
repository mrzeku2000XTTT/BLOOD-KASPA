# Ordinary IBD: local authority for locator negotiation

This is part of the Blood implementation of Kaspa, not a new chain and not a Rust runtime wrapper. The new native command joins the **existing** unified node's persisted startup View to its ordinary IBD state machine. Previously the lower-level session accepted an externally supplied status vector. Here that vector is built only by looking up the hashes from a real, decoded locator envelope against the node's opaque local authority. A header plus an isolated body in the durable acquisition catalogue is still **unknown for negotiation** until consensus has admitted it. At present only the configured, authenticated TN10 genesis may count as known.

From the established unified CLI, after ordinary init/seed:

    <node> --offline-acquire PREFIX ROSTER ROSTER_SHA locator-review FRAME SHA [ZOOM_FRAME SHA]

FRAME is a binary protobuf KaspadMessage (not gRPC-framed), field 54, with no nonzero request/response route. The separate SHA identifies the expected file; it does not attest to network origin. Original roster pins, persisted lifecycle and configuration checks are still required. The output says whether the locator is negotiated, has no shared block, needs a zoom, or needs a fresh full locator. It gives the highest *authenticated* known hash or exact next bounds where applicable. The CLI covers one initial locator and optionally one zoom using a deterministic replay clock. Existing session limits and the 64-hash limit apply. No actual peer request, peer session, network writes, downstream proof selection, header/body admission, UTXO state, or sync claim.

## Verify offline

With the pinned Blood 0.0.22 toolchain, native Clang, recent Rust (tested with 1.95), and the hydrated local reference/fixture sources, run:

    HYDRATED_SOURCE=/path/to/reviewed/source BLOOD=/path/to/blood RUSTC=/path/to/rustc ./test.sh

Staging verifies the prior unified stage ledger and overlays only the new command, help, dependencies and tests in a private copy. The Rust oracle compiles the actual negotiate_missing_syncer_chain_segment method from protocol/flows/src/ibd/negotiate.rs at upstream 2607c4629fe3eddad4e957247c6955358fc96e04 (file SHA-256 ee10809db1a8af684fffae5eb8191f52b18a4ba24e5bac4207cb8a6bc0d61fc3). Its only services are deterministic fixture lookups and pre-supplied locators. Rust is **not** linked into the Blood node. The CLI tests build a real private lifecycle by ordinary init/seed/body calls, compare outcomes and bounds to that reference, and hash every durable file before and after each review. Fixtures intentionally model peer order; the candidate ID and bound body are archived TN10 evidence, not new peer traffic. This is a read-only acquisition integration, not a synced Blood node.
