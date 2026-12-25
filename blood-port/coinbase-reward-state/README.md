# Coinbase reward state integration (offline)

Bounded native Blood implementation of the linking/accounting portion of the
pinned Rusty Kaspa v2.3.0 virtual processor, commit
`2607c4629fe3eddad4e957247c6955358fc96e04`. It links the actual source
header/body data, accepted-transaction state replay and the current
coinbase-context validator. It does not generate a transaction, operate a
wallet or node, mine, sign, spend, broadcast, or admit blocks to real state.

## API and precise trust boundary

`replay_and_validate(network, immutable_base_utxo_state, current, mergeset)`
takes explicitly trusted complete consensus membership, GHOSTDAG blue/red
lists, selected parent, source block headers and bodies, DAA-excluded set,
and accepted transaction slots with fully populated acceptance witnesses.
Every source appears exactly once, and the exact complete acceptance set of
each must be supplied. A caller-provided completeness flag is necessary but
is **not proof** that the membership or acceptance data is authentic.

1. Check the one-to-one member/context IDs, all lists for duplicates and
   required disjoint coverage, selected parent first blue and first
   consensus-order member, blue count at most K+1, total count at most the
   pinned mergeset limit 248. Check blue and red orders as subsequences of the
   complete consensus order and verify the increasing source header blue
   work/raw hash order **after** selected parent. No color calculation or DAG
   reachability is inferred. The current header's first direct parent must
   be the selected parent.
2. Parse each canonical header/hash and supplied protobuf body with existing
   verified sibling parsers. Recompute actual source header hash and actual
   body full-transaction-hash Merkle root; match both to the corresponding
   source block ID and header root. Current and all source members are
   ordinary version2 headers with version1 coinbases. Reject malformed,
   missing/inconsistent body, duplicate transaction IDs, additional coinbase,
   and same-source transaction chaining. Hash links provide identity but
   not proof of accepted chain ancestry, PoW or consensus validity.
3. Cross-check the pinned arithmetic independently against linked metadata:
   current blue score = selected-parent blue score + blue count; ordinary
   DAA score = selected-parent DAA score + eligible mergeset count. Recheck
   every DAA exclusion against the exact linked source blue score threshold
   `max(current_blue_score,26440)-26440`, with 26,440 from the pinned
   parameter getter (strictly below threshold is excluded). The special
   genesis/origin cases are explicitly out of scope. This does not derive
   GHOSTDAG coloring, required bits, or window membership.
4. Decode subsidy and miner script/version from each **actual source
   coinbase payload**. Its blue score and subsidy must match its own header
   and pinned historical/current schedule. Source payout validation and
   prior admission are trusted separately. Match each accepted slot's two
   hashes (ID and full hash) to the actual source transaction at that
   ordinal. Require the selected-parent coinbase and all selected-parent
   transactions exactly once (slot0 first); other blocks accept only
   noncoinbase slots, strictly increasing in ordinal. Nonaccepted slots
   contribute no fee. Reject same-source chaining even if supplied as
   accepted (Rust's per-block parallel validation would not see it).
5. Flatten the actual source-order acceptance witnesses, call the unchanged
   `accepted-tx-state.replay` once at the linked current header's POV DAA score
   with pinned maturity and mass parameters. That module recomputes IDs/full
   hashes, checks exact populated UTXOs, fees from consumed/created amounts,
   maturity/sequence/mass arithmetic and reversible state. Caller-provided
   fee claims are *verified* against state, not used as arbitrary sums.
   Partition actual returned fee receipts by each source block; selected
   parent coinbase contributes zero fee. Checked per-block and aggregate
   fee sums must agree with replay total. Reuse reward accounting for
   ordered blue and red records, preserving DAA nonmembers' rules:
   excluded blue fee and subsidy not paid; excluded red fees still paid.
6. Bind the actual **current** header/body coinbase hash and canonical bytes
   to `coinbase-context-validation`. The expected values and payout
   scripts are derived from the same preceding accepted-state receipts and
   linked source payloads, not from independently supplied totals or current
   output values. Its current header blue score, subsidy, ordered payout
   amount/script/version and final red recipient are validated. On success
   return read-only derived reward rows, immutable accepted-state result
   including reversible net diff, and validated current coinbase receipt.
   On refusal return no result/state mutation. The current coinbase itself
   is not added to the replayed state; the selected-parent coinbase is,
   as upstream does.

Bounded lab limits: 248 source members (K+1 max blues), 64KiB per header,
2MiB aggregate current/source body/header input bytes, and existing
accepted replay's 128 total accepted slots, 2MiB total acceptance wire,
512 touched keys, 8MiB receipt data, 1,024 UTXO rows and 256 net side
rows. The sibling structural body parser currently supports only its v0/v1
subset with 128 transaction/input/output rows, no covenant-bearing outputs.
These are **not** full consensus capacity claims. No authoritative source
acceptance set computation, general transaction script or covenant
authorization, absolute lock time, complete source block isolation,
historical/genesis context path, independent state-root/seqcommit or
pruning/chain validation is supplied here. A complete accepted-state and
GHOSTDAG witness must come from externally validated, authenticated state.
Never use synthetic fixtures as authority for actual funds.

## Independent evidence

The fixture generator reads the pinned subsidy data and prior independently
encoded synthetic accepted-state fixtures. Python separately packs source
header/body fixture bytes, computes public BLAKE2b block/transaction/Merkle
hashes and the public fixed-domain BLAKE3 ID for synthetic coinbases (using
the earlier verified independent one-chunk fixture implementation), and derives
integer expected fees from synthetic consumed/created UTXOs.

One complete heterogeneous synthetic case has four source blocks, shuffled
context record input but verified consensus order, actual source header and
body roots, source subsidy rates on both sides of Crescendo, selected-parent
coinbase and three accepted noncoinbase transactions. A duplicate transaction
in a different source body is explicitly **not** accepted a second time.
Actual state fee receipts yield 100,000 / 100,000 / 0 / 100,000 sompi per
source (300,000 aggregate); only 100,000 from the non-DAA red becomes its
combined red payout, and the excluded blue's fees are not paid. All three
expected current payouts match their parsed script/value and actual full
hash. The exact final UTXO state and reversible diff are checked.

**32 tests** including one complete accepted-state/payout chain; explicit
partition/list/order, linked header/body, parent, blue-score and DAA-score
arithmetic, non-DAA membership, missing/extra/duplicate/index/hash/fee
witness guards, source subsidy mismatch, bad payout value and red script
despite independently matching header/body hashes, same-block dependency,
invalid input witness and original base immutability. One actual bundled
public source archive row from `goref-notx-5000-blocks` matches the full
header hash and coinbase-only Merkle root with actual parsed bytes. It has
custom 1-BPS params, not default TN10; the default schedule correctly
refuses its subsidy. No public full authenticated default-network reward
state or external node acceptance is claimed.

`source-receipt.json` contains source/archive/fixture SHA-256 and all
independent synthetic expected values. `verification.log` records exact
staged source hashes and engine results. The test runner stages prior package
files byte-for-byte into a temporary declared Blood workspace; previous
packages were not modified. No upstream Rust executable or live SDK was used.

Run with verified offline Blood 0.0.22 and native clang-19 toolchain already
configured, using a workspace scratch TMPDIR:

```sh
python3 generate.py --check
python3 run_tests.py /path/to/blood vm
python3 run_tests.py /path/to/blood native
```

Verification: independent regeneration passed, complete staged workspace
compiler check passed and adapter lint zero findings; **32/32 VM and
32/32 native** (zero failed/skipped/refused).

## Pinned references

- [Virtual UTXO processing and reward aggregation](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/virtual_processor/utxo_validation.rs)
- [Accepted transaction index/ID records](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/acceptance_data.rs)
- [GHOSTDAG ordered mergeset](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/model/stores/ghostdag.rs)
- [GHOSTDAG score](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/ghostdag/protocol.rs)
- [DAA membership and score](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/difficulty.rs)
- [Coinbase source data and reward rules](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/coinbase.rs)
