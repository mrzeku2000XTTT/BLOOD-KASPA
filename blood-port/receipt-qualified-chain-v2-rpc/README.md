# Original archived GetVirtualChainFromBlockV2 — explicit NONE only

One previously unavailable official RPC method (1114→1115) in the existing
qualified archival scoped dispatcher. Exact original Rusty Kaspa v2.3
source, schema, original Custom450 archived header/context and existing
cold selected-chain/evidence owner. No new store, current network,
listener, state mutation, funds, signing or GitHub change.

The original Rust v2 query uses selected-parent-chain differences:
removed high-to-low, added low-to-high to known sink; added count limited
by mergeset-size-limit*10, then (when requested >0) trim the trailing
added blocks until their saturating blue-score distance from sink is
**strictly greater** than minConfirmationCount. Removed path stays
unchanged. It then applies the original complete merge-source count
budget, retaining one complete acceptance group per surviving added
hash. The original Custom450 configuration explicitly has
mergeset size limit64, so its original budget is640.

Original RpcDataVerbosityLevel::None sets only optional header hash;
all transaction optional projections are empty and are excluded by
the original converter's is_empty checks. The implementation therefore
returns the actual original accepted group with that verified header
hash and zero accepted transaction projections; does not invent any
transaction ID/receipt. Requests must explicitly encode the presence
of NONE (enum zero). Missing verbosity defaults to FULL in original,
and FULL, HIGH, LOW are not supported by this archival scope.

All queries join the existing sealed selected-chain view and
original complete qualified acceptance/reward receipts 213–222.
Earlier start or unqualified added paths refuse, unless earlier added
rows have legitimately been removed by the original confirmation
trim. The original archival source does not establish current
retention root or virtual DAA and cannot answer a real current block
count. There is no red inference; no current RPC fallback. Existing
scoped session is revalidated against physical journal and catalogue
before output. Existing 4,096-byte per-RPC and 16-frame ceilings remain.

## Actual verified

Check and index lint 0; VM5/5 and native11/11. Unchanged current owner
check/lint0, native6/6. Separate native read executable check/build
succeeded. Used exact previously freshly rebuilt detached fixture writer
SHA256 12e3d630002e455b11b1dfdbaa7bfd6d806cbcfc299f50f5633fe961197b6ccb
to avoid another compiler cache.

34 actual native processes. Independently encoded official protobuf:
120 exact successful historical v2 responses, including 57 exact
optional header groups, 99 removed hash occurrences, 64 confirmation-
trimmed cases (including original threshold equality). Another 60
real alternative paths crossed earlier unqualified receipt scope and
returned exact scoped refusal instead of inventing evidence. Three
actual active states 220→222→221; both original equal-root sibling
directions produce one distinct removal/addition without positive
confirmation and removal only with positive confirmation. 42 existing
current responses and 12 prior reward/color responses remained exactly
unchanged; 3 current v2 requests, stale pin, malformed late request,
unknown hash, default and richer verbosity refused. Physical catalogue,
checkpoint and WAL files unchanged on all reads.

The Python oracle independently reads exact original archived GHOSTDAG
selected parent chains/header blue scores/source mergeset counts and
original configuration, then builds expected protobuf via the official
pinned schema; no Blood output serves as expected input.

## Reproduce

Blood0.0.22, staged Clang/LLVM19, exact Rust reference
2607c4629fe3eddad4e957247c6955358fc96e04 and protoc/vtkprotoc-pv5.13.

```sh
python verify.py --blood-port /path/to/BLOOD-KASPA/blood-port \
 --rust /path/to/pinned-rusty-kaspa --blood /path/to/blood \
 --receipt /path/to/private/result.json
```

Optional exact prior --accepted, --join, --partition, --prior, --crash,
--query, --rpc, --dispatch, --reward, --color package paths; --work-dir
preserves scratch evidence. Optional --reuse-writer accepts only the
specific verified prior executable checksum above; by default verify
rebuilds a fresh writer. Native actual CLI executable is not published.
VERIFICATION.json records the measured owner test outputs and hashes
from the staged native verification / independently rerun wire harness.
No raw network capture or live authority.
