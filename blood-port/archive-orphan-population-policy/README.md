# Original per-input provisional population and orphan dependency review

A separate Blood-native review of original Rusty Kaspa v2.3.0's input
population and incremental orphan output callback. This is not another
archive root replay or a live mempool. A populated provisional slot is
**not an authenticated UTXO, not a valid spend and not admission**.

## Exact bounded behavior

- Original populate_mempool_entries walks the candidate inputs in order.
  When another main-pool transaction produces a matching output, the
  slot is filled with the producer's exact value, script version, script
  bytes and optional covenant ID. It overwrites a prior slot for a known
  parent; an unknown parent leaves any prior slot untouched. An invalid
  known output index returns the precise partial review up to that input.
  The original sentinel is UNACCEPTED_DAA_SCORE = u64::MAX with
  noncoinbase status. All provisional entries here have this marker and
  a distinct type. Neither type can be converted to a rooted state.
- Original accepted-output callback visits producer outputs by output
  index, finds the orphan that owns each referenced outpoint, fills
  only a missing slot, and leaves an already populated slot byte-exact.
  A multi-input orphan remains waiting until **all** slots are filled.
  Newly completed orphan is removed without its redeemers first; then
  it either passes the accepted-ID and count-only RBF policy checks and
  is released for **postvalidation**, or is dropped. High priority uses
  Forbidden and a first conflicting main owner drops it, low priority
  uses Allowed and does not decide the fee threshold in this stage.
  The synthetic callback can be applied to subsequent explicitly given
  producers to examine dependent release ordering, not to simulate
  consensus signing or validate any imaginary transaction.
- Actual source removal/update and capacity semantics: noncascade orphan
  eviction leaves redeemers and their slots untouched; cascading removal
  follows same-pool dependency closure. Removing a main producer with
  remove_redeemers=false clears every affected cached orphan slot for that
  producer while preserving unrelated metadata. The original true
  branch runs same-pool BFS seeded only if an orphan with the given ID
  exists; a removed external/main producer is not an orphan root. This
  narrow current upstream behavior is modeled, not endorsed as a
  substitute for eventual full revalidation. The control method is the
  orphan-update projection after a specified producer removal, not whole
  main-pool cascade/reorg handling.
- Orphan-capacity room control preserves completed/provisional slots on
  remaining entries, evicts each first low-priority entry in the supplied
  complete iterator order, keeps that entry's redeemers, and refuses
  all-high/no-space (including partial earlier eviction). A zero-cap
  pool disables insertion. Production HashMap traversal order is not
  modeled as deterministic randomness. Same-pool duplicate IDs, input
  conflicts, cycles and invalid known output indices are refused.
- Control inputs are explicit bounded descriptors only, <=64 entries per
  group and <=16 inputs/outputs per candidate; script/covenant and amount
  checks. The only external model issuer is Control. The private actual
  archive comparison uses sealed prior PromotionSession and PromotionStep,
  requires matching previous/current roots, revision, exact tracked
  canonical bytes and old/new statuses, and consumes the actual accepted
  source outputs of the prior sealed ChildProof. A different old session
  at the same root is refused. Synthetic operations cannot act on the
  archive comparison model. This neither introduces provisional current
  UTXOs nor mutates the old archived/pool state.

## Evidence

Fourteen original Rust/Python control cases with 19 exact transitions,
including direct partial fill error, supplied data overwrite/preservation,
multi-parent partial completion and output order (P1 releases one
orphan, P2 releases its previously partial peer, later supplied event
releases the dependent), accepted-cache race, high/low conflict,
producer invalidation versus same-pool cascade scope, orphan capacity
partial rejection/all-high/disabled, noncascade retention and cascade
diamond. The original Rust and independent Python agree on ordered
released descriptors, exact retained/returned slot metadata, drops,
removals and capacity status. The reference cloned pre-notification
state and ran the actual original unorphan error check to identify
dropped reasons; only successful candidates expose returned slot bytes.
Blood independently also checks deterministic fill-by-input order and
provisional metadata from the Python controls.

A real native comparison uses the earlier sealed verified 688→691
promotion event on the original signed source694 orphan. At root688,
source689 is locally ready but output1 is **authenticated absent**.
Original pre-population would set the provisional DAA sentinel and
10,999,999,999 sompi; the new native rooted-aware engine still reports
zero authenticated inputs. At the actual accepted source689 event the
original callback projection releases the orphan, provisionally populated
with the same output data and sentinel. Its exact **rooted** row691
record instead has DAA690. Prior real Blood full-state acceptance and
cryptographic recheck verified the unchanged original descendant,
digest c0c54357d4fb595447c784be9c377d37583a753804159f95eb30ce2350588dc1,
fee2 and normalized mass2036. Unrelated actual orphan source1984
remains queued. The original child691 own verified-but-unapplied body
never emits an accepted output event. Caller cannot replace the actual
archived receipt with an arbitrary notification or claim the sentinel
is proof of acceptance. The rooted review remains archived only.

The isolated Rust reference compiles original populate_mempool_entries,
get_unorphaned_transactions_after_accepted_transaction, unorphan_transaction,
the earlier original remove/eviction/BFS/outpoint and RBF count-only methods
from exact public source. Small std fixture adapters supply the transaction,
UtxoEntry, explicit clock, maps, debug/log formatting and field shape; no
upstream native chain execution or production signature generation.
Original Rust method bodies and source hashes are verified, not published
as shipped production Rust. Reference compiler local 1.85.1, exact source
pins; let-chain feature is enabled only for this scratch reference.
No consensus validation parallel manager loop, provisional readiness
admission, actual current RPC write, signing, durable mutation or network
broadcast is implemented here.

Blood0.0.22 check/lint zero, VM 1/1, release-native 2/2 including the actual
archived comparison, positive external query and 5 compiler refusals of
private model/issuer/event/transition. Source-stage manifest has 64 files.

## Reproduce

Fetch only public pinned references/corpora:
`python3 blood-port/cli-replay/fetch_public_corpus.py`.
With local Blood0.0.22 and LLVM/Clang19 run
`bash blood-port/archive-orphan-population-policy/test.sh`.
For independent fresh original compilation:
`RERUN_RUST=1 RUSTC=/path/to/local/rustc bash .../test.sh`.
The default independently validates the committed Rust oracle, source
pins and stages frozen prior packages in disposable network-isolated
scratch. No existing state or previous package is edited.
