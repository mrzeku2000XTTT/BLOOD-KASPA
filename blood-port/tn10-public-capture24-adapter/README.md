# Public current TN10 capture adapter: 19 → 24 visible headers

Pinned Rusty Kaspa v2.3.0 commit
2607c4629fe3eddad4e957247c6955358fc96e04. Blood 0.0.22. This source
adapter extends the existing independently verified current public header
and exact transaction witness projection. **No newly observed P2P
traffic, missing historical predecessor fabrication, mining, signing,
currency movement, or current-network admission.**

## Genuine source and independently reconstructible wire replies

The original immutable same-batch public capture is pinned by SHA256
e04a16f1c021b0aea8b1fb1935755080934c8472da41fb7ec081b44e089b364e.
Prior header projection contains 251 actual fixed-proof headers. Prior
transaction-evidence package published 237 exact canonical body
preimage sets of that same capture, explicitly excluding 14 unsupported
projection cases. This adapter uses only the actual first 24 records;
all corresponding original body witnesses exist, none is an excluded
record. It does not extrapolate missing history. The five requested
blocks are genuine rows17,19,21,9,11, with exact original same-block
transaction order and all header fields, nonces and canonical bytes
unchanged.

Generate independently pinned KBNACQ01 runtime roster source sets,
KBNBODY1 local seed body, official field10 request envelopes and field2
block response envelopes. The originally captured REST data is not
peer packets: response/request route metadata are explicit offline test
values, independently reconstructed using the exact pinned public
messages.proto and p2p.proto via local official protoc. The generator
separately decodes protobuf fields and reconstructs canonical original
header and transaction hash preimages, verifying all original bytes,
transaction IDs, full hashes and block Merkle root. Independent
original fixed-proof receipt is bound by exact header identity;
runtime unified node performs actual fixed-proof verification.
No signature keys or signing operation are needed to use these
already supplied original public transaction bytes.

The original row21 response carries 102 existing public input
references across two ordinary transactions, row11 carries 48 across
six ordinary transactions. Both have actual independently measured
declared block isolation masses within the pinned limits:
row11 compute56700/transient26160/storage0;
row21 compute115048/transient49312/storage0. These are **body isolation
only**, not contextual spend, fee, available UTXO or script acceptance.
The separate minimal Blood wire test decodes each real protobuf and
compares exact canonical header, all transaction preimages/IDs/full
hashes and actual supported body isolation totals, plus local
row23 seed body. Passed six actual VM tests.

## Bounded acquisition fixture

Independently verified reference inventory is original header rows0…23,
pin 19c65ac72d3315d322f8900d7b04e527a4eabe5e582981f5b0e73e1c575a37e2.
Initial visible source contains 19 rows (all except 9,11,17,19,21)
in original order, pin
a438b8bf4d3860d0e24cd681834c8f9ed49850a4ba79342c3eb4836645daf6bc.
This is a captured source subset, not an assertion that the initial
19 have authenticated predecessors. Target23 stable canonical ID
85a984379007c8469fdaf5eade18e4dfd81cccc3555066bd7a3eadce7e5e2521.

Seed route800, batch1, nine required direct reference IDs, five of
which are in exact captured reference inventory. Select actual
primary target dependencies first, otherwise any needed visible
target's available captured dependency, respecting in-route order.

| Stage | Actual route | Original captured row | Routed body tx count | Existing input refs |
|---|---:|---:|---:|---:|
| 1 | 806 | 17 | 1 | 0 |
| 2 | 807 | 19 | 1 | 0 |
| 3 | 808 | 21 | 3 | 102 |
| 4 | 804 | 9 | 1 | 0 |
| 5 | 805 | 11 | 7 | 48 |

All five routes can be staged before one expansion with route809.
Initial19 visible/19 candidate records, explicit local body23 adds one,
five real routed evidence records bring count25, final24 source rows
add 24 independent source-bound evidence records =49 below existing
64 cap. Two source sets only; eight actual candidate generations.
After expansion, five genuine unknown external direct references
remain on routes809…813. The independently known reference inventory
has no further available captured responses. True historical
processing pruning authority, inherited windows and accepted states
are all unavailable, including for the enlarged scope.

The independent fixture-manifest.json includes every generation,
catalogue, checkpoint, event tape, phase evidence, exact per-target
dependency closure and aggregate multiroute closure/phase digest.
Expected terminal generation
df5c3b9a607e034b99043092e793b56826d1d3fbacf7a3902f9cbfbabf06f33e,
catalogue a63a0ebd085bc2a7b6f89b9bddc0aa7c6e2680e5362ace43f870e072498ad22c,
checkpoint ed478ca933b7a6b1daa91adfb53b375347618f46ff1f22d6ccf72207000cd6c8,
multiroute closure
4a3642be86b4c902f4b0e4f693cf7fdc58340d32d11b0b442e4e6c084d7370b3,
phase 868dbf781521be638db81ca1e5dc2e26e76b2601d67dde6cca6afa9346393268.
Actual frozen unified native CLI replay independently reported these
eight exact states and refusals in separate
tn10-unified-capture24-runtime/VERIFICATION.json. No duplicate heavy
runtime executed here.

## Reproduction and hard producer/consumer separation

    python3 generate.py --check
    python3 generate.py --check --emit /private/fixture-directory
    python3 generate.py --check --split /private/split-directory
    python3 generate.py --check --source /private/verification-source
    BLOOD=/path/to/blood bash test.sh vm

Use the explicit independent outer file/source/response digests from
fixture-manifest.json. --emit is a flat test fixture for native CLI
test runners. --split creates separate producer/consumer directories:
producer receives only the five exact response wires and manifest;
consumer receives public canonical roster, request hashes/wires,
manifest and known local seed body23. No producer response bytes
are included in the consumer directory. --source produces the isolated
producer wire-verification Blood tests, not a runtime client source.
Generator uses already pinned local source/proto and does not access
network or execute any peer. If the prior larger body projection is
absent in clean checkout, its verified bounded materializer restores
exact requested data.

Independent primary pinned source rules: [transaction hash serialization](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/hashing/tx.rs),
[P2P schema](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/p2p/proto/p2p.proto),
[message envelope schema](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/p2p/proto/messages.proto).
