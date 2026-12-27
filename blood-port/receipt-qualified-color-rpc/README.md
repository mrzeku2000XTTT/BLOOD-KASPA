# Official archived GetCurrentBlockColor in the existing qualified RPC owner

Implements the previously unavailable **archival-only** official RPC envelope
1110 → 1111 against the exact existing immutable historical source and
cold selected-view identity. No normal-network listener, current authority,
new store, reward enlargement, wallet, signing, mining, funds, or GitHub update.

## Meaning of the result

The original Rust v2.3 `get_current_block_color_call` returns a boolean only
when `get_merged_block_context` locates a real selected-chain merger. No merger
(or missing original context) yields `RpcError::MergerNotFound(hash)`, **not a
false/red color**. Original gRPC converts the error to its exact string:
`Block <hash> doesn't have any merger block.` and places it in error field
1000. The original sources, error converter and protobuf schema are pinned.

The two archived RPC methods now share one actual bounded first-merger
traversal. It uses the same already-sealed original all-blue ordered merge-set
receipts and selected chain (213–222). The prior reward query still validates
all required original coinbase output details. The color query only uses
the sealed merger identity and original block identity, not caller rewards.
Rows outside certified color coverage refuse explicitly. There are **no
original red rows in this bounded proof**, so no red or arbitrary future
selection claim. The underlying selected-path receipt identifies the real
merging block even for different original sibling tips with the same
UTXO and sequence roots. Unknown local hashes and known retained unmerged
rows use the original typed merger error; earlier retained rows outside
scope refuse with a distinct archival coverage error. Inputs are exact
single-hash requests, lowercase canonical error hash, no extra fields.

The established scoped route rechecks the exact cold read identity before
releasing a response; stale identities and malformed mixed batches refuse
without partial bytes or disk changes. The existing current TN10 path is
unchanged and refuses this method, including when a valid current response
preceded it in the same batch. Archive lifecycle identity is not current
consensus authority.

## Reproduction

Source-only package. Previous exact reward/query/dispatch package source
fingerprints are checked by staging. No source or fixture mutations. The
independent oracle reads the genuine original compressed Rust archive and
pinned original context rows; it reconstructs actual child/past topology and
uses the ordered blue-work/raw-hash first-chain-descendant search to determine
original color. It separately rechecks all prior reward responses, and
encodes expected response bytes using the original pinned official protoc
schema. No Blood output is an oracle input.

Run with Blood 0.0.22 and staged Clang/LLVM19, pinned Rust reference
2607c4629fe3eddad4e957247c6955358fc96e04, and protoc/vtkprotoc-pv5.13:

```bash
python verify.py --blood-port /path/to/BLOOD-KASPA/blood-port \
    --rust /path/to/pinned/rusty-kaspa --blood /path/to/blood \
    --receipt /path/to/private-result.json
```

Use --accepted, --join, --partition, --prior, --crash, --query, --rpc,
--dispatch, --reward if previous packages live in separate scratch folders.
A detached actual native fixture writer stages three original selected
generations (220, 222, 221). All read requests run in private network/PID
namespace with independent original schema roundtrips and unchanged file
checks. VERIFICATION.json contains the test receipts and source fingerprints,
not any raw network captures.

## Verified exact results

Fresh independent staged build: archive owner check and lint 0, VM 4/4,
native 9/9; unchanged current owner check and lint 0, native 6/6. Both native
executable and detached original fixture writer built successfully.

23 actual native process calls. All 30 real archived color RPC replies
match independently encoded official protobuf bytes (19 Blue, 11 precise
MergerNotFound; 0 Red); three uppercase original sink-hash cases reproduce
canonical lowercase errors. Original row220 is unmerged at tip220, then
has original merger222 at tip222 and original merger221 at equal-root
sibling tip221. 30 prior reward responses and 42 original current parity
responses remain byte-for-byte exact. Stale identity, prior scope, unknown
hash, malformed/missing hash and three current-route color requests all
refused correctly. Every read kept all three private disk files unchanged.
No public/current synchronization or reward/spendability claim.
