# Native bound historical P2P score and selected-chain locators

Add the actual official locator contracts to the already verified
same-running native archived-state reader. This is original public
Custom450 Devnet **skip-PoW archival** evidence only, not a current TN10
or mainnet node, public peer, live sync, current status or admission.
No discovery, advertisement, external peer, mining, transaction
submission, or real funds. Retain exactly the previous live upstream
459-message h2c proof/trusted/UTXO/SMT/ordinary receipt, original retained
depth and virtual path/reorg gates and original durable archive state.
The same native receiver becomes a bounded local P2P reader after state
validation, then independently connected native requesters query ancestry.
No raw expected response fixture or producer-only body data is supplied
to the bound reader or independent requester. Uses the earlier exact
on-demand header/body contract unchanged; port remains literal 127.0.0.1
in fresh verified private loopback/PID namespace, no external route.

## Distinct pinned Rust contracts

Frozen Rusty Kaspa v2.3.0 commit
`2607c4629fe3eddad4e957247c6955358fc96e04`, exact source pins in
`SOURCE-SHA256.txt`:

- `consensus/src/processes/sync/mod.rs` methods
  `create_block_locator_from_pruning_point`,
  `create_virtual_selected_chain_block_locator`;
  `consensus/src/processes/traversal_manager.rs`
  `lowest_chain_block_above_or_equal_to_blue_score`.
- `consensus/src/consensus/mod.rs` public consensus methods: validates
  explicit known blocks and holds pruning point read guard; selected
  chain locator converts domain error to zoom reset through flow.
- `protocol/flows/src/v10/request_block_locator.rs`,
  `request_ibd_chain_block_locator.rs`, original exact `p2p.proto` and
  `messages.proto`, `protocol/p2p/src/convert/messages.rs`. In v11 this
  compatible application schema/flows remain used.

### `RequestBlockLocator` 46 → `BlockLocator` 5

Nonzero request route echoed exactly as response_id. Derive a known
block's selected-parent chain backwards from the sealed original
History accepted by the earlier archive reader, up to proof point206.
Reject if this chain cannot reach p206, even if its high block is a
known DAG-future block. Independently reuse previously verified pure
`kaspa.peersync.build_locator` on actual original `History.Block.blue`
scores and exact selected ancestry. Each step picks lowest selected
ancestor whose score is >= max(pointScore, currentScore-step), doubles
step; emits current hash before the limit test. Large **actual original
blue-score gaps can repeat exactly the same hash**. This is not an
index-based locator, and deduplicating changes wire semantics. Upstream
limit0 means no early limit, retained chain still terminates at point;
explicit lab limit beyond512 refused (bounded scope, not general Rust
behavior outside this lab). One-hash limit and known equal point valid.

Original row320 limit0 rows
`[320,320,320,316,312,296,265,206]` (scores
319,319,319,316,311,295,264,204). Original branch high219 with selected
path219→215→213→211→206 produces `[219,219,215,213,206]` even though
219 is not on selected final high320 path. Known row212's selected chain
212→209→205 does not reach point206, so refusal; DAG ancestry alone
cannot establish score locator authority.

### `RequestIBDChainBlockLocator` 53 → `IbdChainBlockLocator` 54

Two optional canonical protobuf hash endpoints (omitted low defaults
point206, omitted high defaults selected final high320). Exact pinned
upstream index stepping along the already verified 42-block selected
path, independent of score gaps. Zero route used by actual negotiation;
nonzero explicit route receives exact echoed response id. Existing
bounded view contains only prior eligible 116 archived records: unknown
explicit endpoints refused; equal known endpoints return singleton
including a known off-selected-path row (upstream equality precedes
selected-chain lookup). Distinct known off-selected-chain endpoint
returns **empty reset** to zoom-in (upstream flow converts
`BlockNotInSelectedParentChain` to empty); reverse ordered selected
bounds refuse rather than return reset. The complete original default
locator is `[320,316,313,300,278,240,206]`, exact same earlier actual
archival ordinary IBD first locator. The selected subrange313→320 is
`[320,316,313]`, distinct from score locator. Optional low-only/high-only,
equal off-path212 singleton, distinct known row212→320 empty reset and
explicit nonzero route are exercised. Strict canonical protobuf optional
field shape; duplicate endpoints rejected. No current virtual selected
chain or unknown history claim.

## Same bound service and independent oracle

Reuse frozen `archive-live-on-demand-peer` manifest. Only additional
staged locator files and deterministic narrow dispatch/reader plan
adaptations; previous source files unchanged. Prior `ArchivePeerView`
remains sealed, built only from same-run validated original History
and retained depth/virtual gates. Existing header-response continuation
cannot be interrupted by a locator request; nonzero routes must strictly
increase across existing routed block/locator requests. Original selected
path, branch blue scores, bounds and roots reconstructed independently
from original public archive gzip and official protoc; no prior expected
raw result used by serving native code. Native independent requester
receives exact actual frames, verifies digest and routes and parses
canonical hash lists (allows actual repeated score hashes and empty
selected reset only where schema/result expects it). Request plan includes
outgoing requests + SHA256/field/route/count for expected replies, no
expected reply bytes. Actual external harness compares all sender and
receiver records, independently decodes actual official protobuf,
checks earlier wire/depth/virtual/state markers and compares the exact
43 physical durable files after every connection. After locator query
also requests six actual original selected subrange headers and one
original full block named in the locator, using existing canonical
History on-demand encoding. No new current-state authority or writer.

## Reproduce

Verified Blood 0.0.22, native LLVM/Clang19, protoc and isolated private
TMPDIR. Exact prior source / staged pins and independent original fixtures:

```
python verify.py --blood /verified/blood --native \
 --receipt /private/verification.json --capture /private/actual-locators.json \
 --retain-runtime /private/local-locator-runtime
```

The new actual harness wraps the exact frozen prior native on-demand
harness with deterministic locator case/expectation additions, preserving
all prior upstream and physical checks. No native executable, archive DB,
raw requester fixture or private runtime scratch shipped.

## Measured native result (frozen)

Same original live native receiver/state/retained/virtual/on-demand
server PID3; upstream source PID2, independent positive native requester
PID463. Actual original 459 peer events and exact previous depth/virtual
and durable gate markers checked. Eleven fresh independent native
requester connections passed; positive session 15 requests/15 responses:
five score locator responses (19 hashes including actual repeated
hashes), seven selected-index responses (24 hashes including empty reset
and known equal off-chain singleton), six original headers and one exact
original canonical full block containing two transactions. Actual sender
and receiver raw logs equal independent original protocol fixture;
independent official protoc decodes every actual message.

| Actual scoped case | gRPC | Received messages |
|---|---:|---:|
| Positive full/subrange/branch and ancestry read | 0 | 15 |
| Unknown score high | 3 | 0 |
| Known DAG-future outside pruning selected chain | 3 | 0 |
| Explicit limit513 (lab cap512) | 8 | 0 |
| Score request route0 | 3 | 0 |
| Repeated route after valid locator | 3 | 1 (first valid only) |
| Reverse selected bounds | 3 | 0 |
| Unknown selected endpoint | 3 | 0 |
| Duplicate optional selected bound | 3 | 0 |
| Locator during active header continuation | 3 | 1 (preceding valid six headers only) |
| Unsupported address discovery | 12 | 0 |

All 43 existing actual physical archive files (8 proof,35 state)
byte-identical to independent original physical oracle after every
connection, no current writes. Verified 171 significant upstream and 13
nontrivial new on-demand response-envelope occurrences absent in raw/hex
from native roles and consumer/request plans; short empty/terminal
messages not counted in absence check. 29 exact predecessor pins,
379 staged files, seven package check/lint passes (one inherited
copy-marking advice), 19 VM/19 release native declarations, two external
compiler sealed row/history privacy denials.

- `VERIFICATION.json` SHA256 `28d87d4a7f6969a07c77245b6e2d39567f20847403761c8ae76d10779c3e2ab1`
- `ACTUAL-LOCATORS.json` SHA256 `9fcfcc6457cf1b8e212a0fb3cb025d7542659581c2d9f87b88ae6ac8938430b1`
- `FIXTURES.json` SHA256 `c56c03410e9d84c85caa606f6eeecd1f1cfd73ecf349cb6b66e2ea986b1c1839`
- Source ledger SHA256 `99af420537bcf75dc5cc6c42f966bd345fe116953477a692cc253b1707620850`
- Staged ledger SHA256 `1e814f579de8cfe2c7dff6608bbbaf981d610071ee0b11cba4fd2616100f98d8`

All results historical original archive only; no current-network sync or
adoption claim. Same existing state root, no new writer or unsupported
public node claim.
