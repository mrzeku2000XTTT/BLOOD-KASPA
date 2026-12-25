# Actual TN10 capture at existing 32-header / 64-evidence bound

Pinned Rusty Kaspa v2.3.0 commit
2607c4629fe3eddad4e957247c6955358fc96e04, Blood 0.0.22.
This separate reproducible source adapter builds on the previous
frozen 24-header adapter and actual corresponding public capture.
No cryptocurrency movement, mining, signature creation, live peer
traffic, missing ancestor reconstruction or current-network admission.
The real native runtime can consume the supplied independently pinned
roster/route response files; only the source adapter and minimal wire/
body-isolation test lane are run here.

## Bounded maximum genuine acquisition

The existing Progress source cap is 32 visible headers and its
candidate catalog cap is 64 distinct evidence objects. We maximize
genuine original captured **body** acquisitions while keeping all 32
final headers and performing only one source expansion.

A visible source row is eligible to be omitted initially only if it
is a direct parent of a different retained visible row. Otherwise the
existing real frontier scheduler cannot request it yet. An exact
bitset set-cover search on the pinned actual first32 direct graph
minimizes retained rows, using a secondary objective of minimizing
public input count of retained rows (equivalently maximizing input
coverage of actual delivered body replies). Search explores every
necessary cover choice with an admissible ceil(uncovered/max-newly-
covered) lower bound. It required 204 search calls. Mandatory terminal
rows29,30,31 are retained. The minimum retained count is14:

- Initial visible rows [2,6,7,9,11,13,15,17,20,22,28,29,30,31].
- 18 omitted genuine directly requestable rows
  [0,1,3,4,5,8,10,12,14,16,18,19,21,23,24,25,26,27].
- Actual primary target source row31, canonical ID
  76aa571a2eac427d5fb139f45c92c97237f82d1fff5aa9188c4cc250f6181169.
  Its final captured ancestor closure has 30 rows. Other terminal
  visible rows29 and30 are independently audited by multi-target
  driver; the all-visible-target dependency union covers all32.
- Initial direct frontier19 IDs (18 captured available, one genuinely
  outside the capture), 53 unknown higher reference IDs.
- Final source first32 original canonical headers. Their actual
  fixed-proof receipt is verified, but all header context remains
  unrooted in verified historical authority. Five external direct
  references, 41 higher references, one non-genesis declared pruning
  reference are missing. Final primary conditional suffix13 links,
  zero actual observed DAA/PMT samples in this scope, deficits661/27.
- No local seed body is offered; this is an intentional capacity test.
  Seed14 header proof evidence objects +18 real routed evidence
  objects +32 new source-bound final records =64 exactly existing
  candidate limit. 20 durable candidate generations, two source
  sets, not a fabricated increase to runtime capacity.

## Independent exact source and route schedule

Prior frozen tn10-public-capture24-adapter/generate.py SHA256
4b2896378f9bc538330c42fbac5c1cf03a04ee1166606c34338b256a867c85ba.
This generator imports only explicitly named pure functions from that
verified exact source (no CLI or prior output-write code), reuses
the prior immutable official protobuf schema and exact canonical
header/body projection. Original transaction IDs, full hashes, all
canonical preimages and Merkle root are checked. All original body
projection rows0…31 are present. The five unavailable external
parents are not recovered or fabricated. For every requested body
the official local protoc encoding is decoded back through an
independent field parser to exact original canonical bytes.
Body bytes contain already existing public transaction material,
not new signatures or spending operations. Original headers/nonces
remain unchanged; routing envelope IDs are explicit scenario values.

Seed route900 batch1, initial source pin
3417410fd054101980626ecca227deab74eaad1589dc154858a452a1b84b2eec.
Reference and final32 source pin
cd2ae5a93e7bf1f3b4e23f98367bac60cc5d1115ce88538c6294150275b6b99f.
Actual existing multi-target acquisition priority (primary missing
dependencies first, then other verified targets, preserving strict
per-route order):

| Stage | Route | Captured row |
|---:|---:|---:|
| 1 | 914 | 27 |
| 2 | 915 | 26 |
| 3 | 900 | 1 |
| 4 | 901 | 0 |
| 5 | 902 | 3 |
| 6 | 903 | 4 |
| 7 | 904 | 5 |
| 8 | 906 | 8 |
| 9 | 907 | 10 |
| 10 | 908 | 12 |
| 11 | 909 | 14 |
| 12 | 910 | 16 |
| 13 | 911 | 19 |
| 14 | 912 | 18 |
| 15 | 913 | 21 |
| 16 | 916 | 24 |
| 17 | 917 | 25 |
| 18 | 918 | 23 |

The unknown route905 is never supplied a response. Commit one
independently pinned expansion at route919; final routes919…923
remain unavailable. Received bodies total48 original transactions
and 216 original input references; all 18 real protobuf responses
passed exact native-language body decoding and isolation in the
minimal Blood VM lane, not contextual accepted transactions.
Maximum response length13,512 bytes. No source data invented.

Independent terminal generation pin
6c3bf9a54a4f312547850808dc7b2fe7e78a96b3aa9227b19ff59df9267c92c0,
catalogue 90d05c6acbdfec65b61ad8a3f91f7d6b39053fb605314510cf9c1a04216da347,
checkpoint af6faa5f4138e36dcc07f90ced7958cee4b4dd9a48a74cb9ade084a296b10275,
multiroute closure
1a5c2e4af07ad715496649c6c5e86f28949a985834f9946cef4c75577a6ec193,
phase 3dcf044a2516bf0fbd85a9fb6cc4e619865a74a3c6706ff54930a1bfd8c7738d.
fixture-manifest.json includes each exact generation, catalogue, tape,
checkpoint, phase, route, closure, all-target context pin and source
pool audit. Generation values are independent runtime expectations
until the frozen unified executable actually replays this fixture.
This adapter does not claim an independently executed full node or
all20 actual native persistent states; that is a separate test.

## Reproduce and split producer/consumer

    python3 generate.py --check
    python3 generate.py --check --emit /private/fixture-directory
    python3 generate.py --check --split /private/split-directory
    python3 generate.py --check --source /private/verification-source
    BLOOD=/path/to/blood bash test.sh vm

--emit provides a flat test fixture to native CLI test runner.
--split keeps the producer's 18 reply files separate; consumer gets
only independent expected digests, public canonical roster and
request wires, no reply bytes and no local seed body.
The explicit whole roster expanded32.roster is166620 bytes,
SHA256 dd51e5d762ec087581d5ea5ea6276d6cf83844ecc67091cd6c99fedc9bf91570.
--source produces the independent producer wire-verification tests,
not runtime consumer code. Clean generation byte comparison and
split inspection verified exact original fixture and separation.

Minimal Blood VM check/lint0, **18/18 actual original body wire
decode and isolation tests passed**, including exact original inputs,
transaction IDs/full hashes and independently measured isolation
mass totals. Native runtime/source acquisition remains a separate
integration receipt (avoid duplicate heavy runs). No older source
edits. No funds, live network, nonce search or current adoption.
