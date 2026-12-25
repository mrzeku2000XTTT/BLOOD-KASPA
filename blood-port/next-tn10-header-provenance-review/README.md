# Independent bounded header progression provenance review

Target: the next read-only stage of native Kaspa Testnet 10 sync. This
package never creates a live current header, trusted processing pruning
point, complete window, parent status, stored state or next request.
It handles **two disjoint historical scopes**, not a finished IBD
consensus path.

## Exact source

Pinned official Rusty Kaspa v2.3.0 `2607c4629fe3eddad4e957247c6955358fc96e04`.
Existing independently verified components reused without changes:
- `next-tn10-ibd-header-progression/capture.blood` (SHA
  `c16c92427456ffa402df16979c7903f4cba07f29e488170a935941d6b3753c3e`):
  opaque Observation including direction, exact raw outer envelope,
  monotonic sequence, captured range/chunk/credit counts, optional
  antipast and canonical header witnesses. This owns framing, routes,
  and time; no duplicate receiver in this package.
- `tn10-header-bundle-context`: canonical header hash, actual original
  fixed-nonce PoW with no skip-PoW, measured level, original declared
  target, conditional parent/reachability and local DAA/score/work.
- `peer-pruning-wire-sync` actual opaque ProofReview;
  `next-tn10-trusted-transcript-binding` exact canonical proof-content ID.
- `next-tn10-ibd-header-regression` pinned actual public original archive
  header canonical bytes and independently official-protoc-reconstructed
  header frames. Replay timestamps are fixtures, not historical
  observation times.

The original prior public header projection is
`tn10-header-bundle-context/public-header-bundle.json.gz`,
SHA `6b31af1832280d1e4c849e82da480234a4e8ad06e4b4563e7de1e95b3ea598ac`.
The previous projection does not authenticate original capture endpoint,
historical admission, or the real current processing pruning point. This
module takes only the two independently pinned exact source subsets, not
arbitrary self-pinned rows.

## Reconstructed non-genesis range

`review_archive` consumes a `VerifiedBundle`, checked canonical source
low header and actual opaque headercapture observation, independently
expected source pin and transcript digest. Verifies every observed row
against the same exact original header source and fixed PoW proof,
then checks each header's only direct parent equals the previous
observed high/step. The earlier source bundle must witness positive
ancestry, complete direct membership and conditional exact single-parent
blue score, accumulated work and DAA score. No current parent status is
inferred. A reconstructed range that structurally reaches high but
reorders earlier known headers is not a valid selected-chain progression.

The archival optional sibling is independently checked as sharing
the terminal block's verified direct parent and conditionally incomparable
in both observed-ancestry directions. This is one observed sibling,
not a proven complete current anticone. All step records bind actual
header ID, canonical SHA, measured nonce proof and level, original
score/work/DAA, known conditional selected parent and exact unresolved
direct ancestry frontier. Missing full 661-sample DAA/27-sample PMT,
genuine prior accepted chain history and actual processing pruning point
remain explicit barriers. The existing numerical backend must refuse
the missing window, not calculate from a fake empty cache.

## Earlier genuine official genesis diagnostic + prior current source

`review_prior_genesis` takes the independently pinned *previous* native
24-row current source and candidate observation (not live state), exact
current candidate canonical bytes and previous persisted-scope receipt
data. The prior scope is hard pinned to actual native
`next-tn10-native-trusted-progression/verified-reference.json` SHA
`80fae76c44a0631889dfa2a3ccb434f24c69d533860ff17742e6e85a392bd670`,
source pin 19c65ac7…, generation df5c3b9a…, candidate review pin
d1f07f47…, lifecycle 35bb344f…, target 85a98437… and declared
pruning point 640d362f…. Checks the exact first 24 original fixed-PoW
source rows, target canonical identity, target's conditional selected
parent 8921b144…, declared target passed, no prior authenticated parent
status, no real DAA/PMT and no current proof.

Uses previous actual native official configured-genesis proof
`peer-pruning-wire-sync/ACTUAL-GENESIS-PROOF.json` SHA
`f1a4bd39db5ad68242619448e8b33fffdc78030885b6ac397251aca7ed6d9b8e`
(251 actual historical structural chunks/refs, exact configured genesis
hash and commitment). Uses earlier actual official singleton locator and
empty Done43 from `peer-sync-checkpoint/fixtures/genesis-capture.json`,
SHA `6f2b0efca7c190fec5860f9c0a1512918a657cef51961f0dfcc1d2082e596f70`.
Locator request and equal-genesis header request are canonically
reconstructed from the earlier source; raw locator reply and Done bytes
are genuine earlier captured responses. Replays these into actual
opaque ordinary headercapture with declared replay times 5/6/7, no
header chunk or acknowledgment. Earlier proof and locator captures are
distinct recorded sessions: this is a **cross-artifact historical
provenance review**, not correlation to a new live peer request or a
claim both were received on one connection. The actual integrated
runtime separately owns current store pre/post-reopen status,
transport and authority. A previous genesis proof and true empty
ordinary range cannot progress a different declared current pruning
point. Both current authority getters always refuse.

## Commitment format and controls

SHA256, little-endian u64 length-delimited fields, canonical domain tags
`KBHPAR01` (non-genesis archive) / `KBHPGE01` (prior current source
genesis replay); no on-chain protocol change. Hash includes capture
source-code SHA, source archive or prior candidate scope pins, exact
range mode/protocol/window counts and endpoint/route/chunk/ack counts,
anti scope, ordered directional records (time, outer field, length,
raw SHA), independently bound source step canonical IDs/PoW/score/work/
DAA and unresolved frontier. The prior-genesis mode also includes
archive proof file pin, actual captured locator file pin, structural
proof-content ID, raw locator request/reply digests, source target
canonical SHA, conditional parent and measured target PoW. Source and
expected binding pins are independent prior references, not issuer
signatures. Receipt remains opaque and read-only.

## Verification

`oracle.template.rs` receives exact pinned upstream method bodies
`check_blue_score`, `check_blue_work`, `check_pruning_violation`,
`check_difficulty_and_daa_score`, `check_median_timestamp`; compiled
actual Rust 1.95.0 tests each real one-parent lineage edge. Bounded
original values fit u64 (range checked), expected accumulated work uses
exact original parent target division. Immutable partial reachability
adapter checks a hypothetical known direct-parent anchor (actual
processing pruning point is not known). Actual window manager adapter
returns an explicit unavailable-window result and refuses to supply
guessed bits/PMT. This checks real Rust constraint and error propagation,
not full actual Kaspa DAA or PMT calculation. Score/work alteration,
unknown pruning anchor and absent DAA/PMT all refuse. Conditioned
DAA increment is independently verified from original data and actual
existing Blood local numbers.

Independent Python derives raw transcript pins, exact canonical source
hashes, previous fixed-nonce independent public PoW oracle values,
proof ID, role fields and frame events from frozen source refs. Blood
executes actual prior receiver/bundle and prior proof ID. The stage
deduplicates identical header parser source and extracts byte-exact
proof-only and provenance proof identity method spans solely to avoid
building unrelated UTXO/transport services in this bounded test.
Production runtime can directly use the unchanged full packages.
No external network operations.

Reproduce: Blood 0.0.22 and LLVM19 native toolchain:
```sh
python -B verify.py --rust-root /path/to/pinned/rusty-kaspa --rustc /path/to/rustc --blood /path/to/blood --engine both
```

## Results and evidence

- **Native 4/4**, **VM 2/2**, check passed, zero lint findings.
- Native original 13 fixed-PoW rows (source pin
  `3fc3afd34f483c3dcf790bc900c8ed6bbb022441ebd24abbcc2a7aa67917f490`)
  give 11 reconstructed selected-chain edges and one conditionally
  incomparable observed sibling, 15 exact raw frames spanning three
  range routes plus separate antipast, independent binding
  `30682bb199b4a7303a4f3ab74be648f9316998edd52a8c8f7adb1c1a30aff9ef`.
  Reduced VM original two rows, one selected edge, four reconstructed
  frames, source pin
  `ac0ad583c67c6b80c76830a5a5cf53bd0456872f9b1fb3e75293f34c1b4f655b`,
  binding
  `d2cb04af1abfc4e0b68cc8d06a2d5b48b56f476681beab5747fff28d6cf57ea4`.
- Actual compiled exact Rust conditional checks on 12 original
  one-parent lineage edges natively and one reduced VM-scope edge:
  score/work and hypothetical local anchor ancestry match; missing
  DAA and PMT and mutated score/work/pruning context refused.
- Prior official actual recorded genesis 251-level structural proof
  ID `4632fc18ff33ada584c6be246d5c280bdeb080bef523ed36d503100f320dad4e`,
  captured singleton locator and empty Done, reconstructed exact
  request, separate historical replay clock, actual original 24-row
  source/current candidate conditional parent and fixed proof,
  independent binding
  `69ce6e076df45f2eaca431c7a24e7a1e094f80f2c184f41789163839fab36023`.
  Wrong prior generation and locator refused.
- Native negative swaps first two genuine reconstructed headers while
  preserving required range high in final position. It completes
  existing structural receiver, then independent selected-chain review
  refuses it. Initial fixture reversing entire chunk incorrectly
  moved terminal high early and failed receiver before this check;
  retained initial receipt makes this test correction explicit.
- Wrong expected transcript digest denied in both engines. All
  actual source records and checksums retained. No current admission,
  actual prune/UTXO application, live peer access, or state write.
