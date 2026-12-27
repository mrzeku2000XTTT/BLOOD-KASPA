# Official archived GetBlockRewardInfo from qualified original reward receipts

Adds one official read-only archived operation (KaspadRequest 1116 → KaspadResponse 1117) to the established scoped Blood RPC dispatcher. The existing current TN10 genesis-only dispatcher, archival identity and local envelope contracts are unchanged. No new live RPC method, no current authority, network listener, store, mining, keys, signing, funds or external peers.

## Original v2.3 behavior and bounded proof

Pinned Rust reference commit 2607c4629fe3eddad4e957247c6955358fc96e04. RUST-SOURCE-SHA256.txt pins original primary source: rpc/service/src/service.rs get_block_reward_info_call, consensus/src/consensus/mod.rs get_merged_block_context, RPC convert/model and schema files. Upstream behavior: unknown if no selected-chain merging descendant yet; otherwise color and merging block hash with optional saturating sink-blue-score minus merger-blue-score confirmations. For a blue block, its index in the merger's blue set selects the coinbase reward output; a selected-parent block may also have an own red aggregate output.

Only original qualified reward rows 213–222 are supported. Existing exact complete archival state/reward proof includes prior original rows213..221 and final receipt-qualified row222. The previously sealed index constructor retains the already-verified small typed reward frames in memory (no persistent format change). Each receipt identity, selected parent, original complete merge-set order, all-blue eligibility and exact fees/subsidy/coinbase output script/version/value is rejoined to existing verified original context. The pinned scope has **no red/non-DAA sources or extra aggregate red output**. Anything outside the verified shape fails closed; no red or arbitrary general reward claim.

The query uses the exact selected historical path in the existing read session, finds its first verified chain block whose accepted original merge-set contains the requested source, redecodes the actual original merger body, and compares the exact indexed coinbase output amount against the already-verified receipt. For a selected parent the actual original own coinbase is also checked to have no extra red-aggregate output. Known retained blocks not yet merged in that historical selected view have Unknown, header only, and three **absent optional** fields. Blue replies contain the exact merger hash, reward amount, and confirmation count including **present zero**; optional zero is encoded explicitly rather than dropped by the existing generic proto3 scalar helper. Header and response wrapping reuse the existing serializer. The local route's read identity is revalidated by the existing owner before releasing any response. No mutation to the current route or physical catalogue/checkpoint/WAL.

Unknown/out-of-scope hashes receive official-format typed archival errors. Invalid hash/extra fields refuse. The existing current dispatcher has no current GetBlockRewardInfo authority and continues to refuse. No current pruning/retention, virtual sink, spendability or live reward guarantee; this is the verified historical selected-view response.

## Independent actual native results

The source-derived Python oracle reads the original pinned Rust archival JSON and original verified context receipt. It independently reconstructs direct-parent children/past reachability and follows Rust's exact ascending blue-work/raw-hash heap search for the first selected-chain merger, then reads the original coinbase output at the exact blue position and independently applies original confirmation/reward rules. It uses the official pinned schema with protoc to encode and roundtrip all expected bytes. No Blood response or caller-supplied reward is an oracle input.

16 actual native processes; all **30** reward responses for original rows213–222 under three actual selected generations (220,222,221) exactly match official bytes: **19 Blue, 11 Unknown, zero Red**; 12 explicit zero confirmation fields and seven nonzero. Original row213 merged by original215, reward 44,000,000,001 sompi; confirmations grow from 2 to 7 with the known selected view. Original row220 at active220 is Unknown. At active222 and equal-root sibling221 its reward is 44,000,000,001 sompi and present zero confirmations, but two distinct original merging block hashes (222 vs 221). This is not a state-root-only query.

All 42 original current parity responses remain byte-identical after archival reward queries. Current reward method refused on every generation, including after a valid earlier current message in the same batch (no partial output). Both stale scope identities, unsupported earlier original row, unknown hash, malformed trailing request handled without altering private files. The existing local scoped read-only dispatcher and original 4,096-byte response and 16-call caps remain unchanged.

## Reproduce

Verified Blood 0.0.22 and staged Clang/LLVM19, official pinned Rust reference and protoc/vtkprotoc-pv5.13. Source-only staging retains exact prior owner sources and small additive reward receipt/projection. Fresh native index and current parity owner regressions, separate local read executable and private fixture writer, exact official payload checks under isolated user/network/PID namespace. No network or external fetch.

```bash
python verify.py --blood-port /path/to/BLOOD-KASPA/blood-port \
    --rust /path/to/pinned/rusty-kaspa --blood /path/to/blood \
    --receipt /path/to/private-receipt.json
```

Optional --accepted, --join, --partition, --prior, --crash, --query, --rpc, --dispatch locate the exact earlier staged packages. VERIFICATION.json contains original-source fingerprints, actual exact response receipts, and the bounded row/color/reward/confirmation outcomes, not raw network captures.
