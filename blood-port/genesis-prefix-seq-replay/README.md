# Configured genesis direct-prefix sequence replay (offline)

Pinned Rusty Kaspa v2.3.0 at commit
`2607c4629fe3eddad4e957247c6955358fc96e04`, native Blood 0.0.22. This
package connects the exact public archived **custom Devnet** genesis
boundary to a narrowly bounded sole-parent chain of coinbase-only source
blocks. It does not operate a live node, mine/search nonces, create or sign
transactions, move funds, admit blocks, or pretend custom skip-PoW test
data is real TN10/mainnet state.

## Actual supported archived prefix

An independent full-corpus scan finds the longest genesis-rooted chain with
one direct parent, only one transaction (coinbase), and current v1 coinbase:

| Archive | Original row indices (after archived genesis) | Length |
| --- | --- | ---: |
| goref-1060-tx-265-blocks | 1 | 1 |
| goref-notx-5000-blocks | 1, 2 | 2 |
| goref_custom_pruning_depth | 1, 5 | 2 |

The paths are not claimed to be a chronological prefix of all DAG blocks;
the last path skips rows2–4, which are other children of genesis. The source
corpora have branches/merged parents beyond these paths, not a longer
pure linear genesis prefix. The public API `replay_archive_prefix` accepts
only the exact prior sealed configured Devnet genesis and corresponding
public archive identities, one or two blocks according to the table. It
fails closed on mainnet missing checkpoint import, TN10/default profile,
wrong identity, missing/extra blocks, siblings and unsupported branches.
A caller cannot submit arbitrary skip-PoW blocks to this API. First child
is checked via the prior `genesis-to-first-child` component.

## Exact second-child checks and derived progression

1. Recompute canonical header digest from actual original bytes, requiring
   sole direct parent to be the verified first child. The pinned parent
   builder represents that prior block at each level it occupies; since
   the first child's higher ancestors fall back to genesis, remaining
   singleton genesis arrays are omitted. Validate an exact repetition of
   the parent across levels 0..parent_level.
   The original source's skip-PoW config still computes its stored
   block level as `max(max_block_level - pow.bits(),0)`. Use the previous
   **immutable supplied-header** proof digest implementation on the five
   actual source headers, and check the result with the independent
   SP800-185/xoshiro/matrix/HeavyHash oracle. **No nonce is changed or
   searched.** All five actual archived proof digests fail their claimed
   target (expected for these explicit test archives, skip-PoW=true).
   The custom max block level is 254; measured source levels are
   `[0]`, `[0,0]`, and `[2,0]` respectively, so custom row5's three
   repeated parent levels are exactly explained, not ignored.
2. Verify blue score/work, DAA score, bits, strict median timestamp lower
   bound, pruning point and actual child header sequence and UTXO root
   against the preceding verified virtual metadata. First block blue1/DAA0
   excludes genesis; second block blue2/DAA1 includes eligible first child.
   The bound stays below the archive minimum difficulty window; exact bits
   fall back to the corresponding selected-parent target. No historic
   wall-clock future bound or full header isolation claim.
3. Parse the real source body, require its Merkle root to match the actual
   header and exactly one v1 coinbase, zero inputs, lock time, gas and
   storage mass, exact reserved subnetwork. Second current coinbase
   requires subsidy 44e9 sompi (the custom 1 BPS deflation month0 at DAA1)
   and blue score2. The one payout must have the first child's actual
   subsidy, zero accepted fees, exact prior payload miner script bytes and
   version, and no covenant. No expected transaction is constructed.
   These are explicit archival custom rules, not default Devnet/TN10.
4. The parent coinbase accepted at index0 has zero outputs, so the actual
   second-block header commits to empty UTXOs, as independently verified.
   For the *next virtual state* add the second block's actual observed
   coinbase output (known transaction ID, output ordinal zero, real source
   payout value/script, virtual DAA score2, coinbase=true) to a new, sealed
   immutable logical/MuHash state. Verify the exact expected nonempty
   accumulator and reversal to the original state. No real ledger
   mutation/export. The block state and virtual state are distinct and
   copied independently from the witness. The next virtual GHOSTDAG
   metadata is blue3, accepted child coinbase at index0, eligible sole blue,
   DAA2 with exactly one difficulty-window sample (interval2), no PMT
   sample (interval10), fallback bits and PMT timestamp as appropriate.
5. Compute exact new sequencing commitment from the previously persisted
   sole active lane tip (not an unrelated fresh anchor), actual second
   coinbase ID/version, virtual context blue3/DAA2, real source miner
   payload leaf (including variable-length header blue-work bytes),
   collapsed singleton active-lanes root, shallow-chain genesis zero
   inactivity shortcut, and actual parent's accepted-root commitment.
   Previous virtual seed matches each processed header's sequence root;
   second-child next virtual root is independently derived but is not
   claimed to have a sole-parent third child to corroborate it.

## Public UTXO corroboration and important DAA distinction

Goref5000 row2's next *virtual* state contains exactly one known public
coinbase outpoint at DAA2 and has independent MuHash root
`75c002a6c27ef75c74e59dfd2843ad2191762dea1fdf4eaa4a780d3908b6a071`.
GorefCustomPruning row5's analogous virtual root is
`af8f632920d80932f33cc52605e59cb078fd98ecbdd05599f49ca3e29545d3cb`.

The same latter archive's real multi-parent row7 selects row5, but its
actual POV DAA is **5, not 2**. UTXO-entry DAA is the *accepting block's*
POV, not the creating coinbase's DAA. Independently recomputing the same
actual observed coinbase output with DAA5 gives exact archived row7 header
UTXO commitment:
`185725105b2df28fa663d8949bfd021a53c1e883b84f8b7ca975d65850680e71`.
The Blood test derives this separately from the actual immutable current
state and authenticated source row7 header identity. It checks that the
observed-DAA commitment differs from the hypothetical sole-parent virtual
DAA2 root. This is **commitment corroboration only**. Row7 is a merged
branch, and the direct-prefix replay explicitly rejects it. No assertion
of its GHOSTDAG coloring, transaction acceptance, pruning, or complete
sequence validation is made.

## Independent evidence, reproduction and limits

Independent Python generator scans all three bundled public source corpora,
extracts exact direct path source row IDs, source config, bytes, actual
coinbase amounts/scripts and header roots. It recomputes header/transaction
hashes via standard-library BLAKE2b, BLAKE3 public-domain transaction ID/
sequence hashes via prior independent one-chunk oracle, exact immutable
proof digests and measured block levels via previous verified independent
local libnettle cSHAKE oracle, and MuHash roots through prior independent
public integer/ChaCha20 oracle. It loads only named oracle function
definitions, never executes their file-writing generator modules. No
network/PoW search or build of upstream Rust is used.

**28 tests**: three actual matching direct prefixes (five public historical
header/body pairs), two exact first-child-only subprefixes, independent
later merged header DAA retiming root corroboration, actual sibling/branch
refusals, network/checkpoint/identity guard, and rehashed negative controls
for score/work/DAA/bits, indirect levels, sequence/UTXO roots, timestamp,
pruning and coinbase payout amount/script. Rehashed synthetic negative
controls exercise the private bound checks *before* proof digest evaluation.
Actual historical headers are the only proof inputs; no synthetic candidate
is mined. Public source receipt contains source archive hashes, all exact
frame/intermediate sequence/PoW/state values, case indices, complete custom
configs and prior oracle/source hashes.

This package does not verify arbitrary longer chains, multiple parents,
full GHOSTDAG coloring or reachability, ordinary-network PoW admission, all
isolation/future timestamp rules, complete merged-state acceptance, scripts,
any noncoinbase transaction, actual synchronization or persistent storage.
Its small bound deliberately avoids claiming general sampled-window
calculations or SMT updates for deep chains. The earlier modules expose
those primitives independently. All outputs are offline replay evidence.

Run with verified offline Blood 0.0.22 and native clang-19 configured with a
workspace TMPDIR:

```sh
python3 generate.py --check
python3 run_tests.py /path/to/blood vm
python3 run_tests.py /path/to/blood native
```

The test runner stages previous code byte-identically, relocates the earlier
root-only toolchain pin and shares two identical dependency namespaces by
temporary manifest changes; original packages untouched. Compiler check
passed, adapter lint zero, **28/28 VM and 28/28 native**; zero failed,
skipped/refused. Exact fixture/source receipt regeneration verified.

## Pinned references

- [Parents builder](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/parents_builder.rs)
- [Public proof/block-level formula](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/pow/src/lib.rs)
- [Skip PoW still calculates level](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/header_processor/pre_ghostdag_validation.rs)
- [Virtual UTXO processing](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/virtual_processor/utxo_validation.rs)
- [MuHash input/output DAA encoding](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/muhash.rs)
- [Sequence commitment hashing](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/seq-commit/src/hashing.rs)

Authority privacy hardening: internal rule/fixture/replay issuers are explicitly private, and test-only oracle proof fixture fields are private where applicable. External direct issuer access is now refused. This is a visibility hardening only; original scoped archive/first-child semantics and immutable fixture evidence are unchanged. Reverified Blood check/lint zero findings, VM 28/28, native 28/28, 2 external compile refusal(s). New source SHA-256 c652988354dd4ec8bc4b2ea242f6a59c6d5b2dc0cd5ba27b8711178f4d66ce75. Original verification logs remain historical evidence; see the new linear validator privacy-regression receipt for the post-hardening result.
