# Bounded IBD selected-header batch journal planning, no current adoption

Stable pinned Rusty Kaspa v2.3.0 commit
`2607c4629fe3eddad4e957247c6955358fc96e04`. Distinct from the previous
single-candidate commit refusal and prior complete archived UTXO-state
plan. This lane models the atomic physical **selected header index**
transition and requires complete source-bound batch recovery. It does
not establish independent authenticated current TN10 state, ordinary
IBD completion, transaction acceptance, a live selected chain, or
current UTXO import. No wallet, signer, public peers, mining, funds,
mainnet or actual node storage writes.

## Historical positive: actual prior verified immutable archive

Reuses the exact existing `archive-persistent-chain-index/index.blood`
private decoder, `selected_chain`, `reorg`, `path_digest` and original
immutable 221-row metadata/body-hash/accepted-past commitment catalogue.
This is public Custom450 Go Devnet with skip-PoW, **not Testnet 10**.
Prior genuine archival replay verified and materialized the original
catalogue, including 11 archival accepted-past checkpoints; this module
reuses only its immutable original selected-chain/header/body provenance.
`pinned-archive.blood` is staged in the exact earlier namespace and
allows `PinnedBatchArchive` only after verifying the **entire exact
88,299-byte** SHA-256 d21eb6180130b4e90d03688c3ccd0466b3c97e5fb2ab5a867f19dbc9bb0ad1b7,
previously established catalogue digest d174380b26d442de396784a73df76ac49ced3baf733615411ceb6ea920e8baa9,
source digest and existing canonical page decoder. It does not mint
original `Verified`, a `View` of active consensus, or a current status.
No arbitrary archive catalogues, skip-PoW option or caller-authority
boolean allowed. Exact local diagnostic scope generation 71a78b98…
commits prior catalogue/source/original archive/full-byte digest.

`initialize` derives a closed revision-zero header projection at a known
historical non-genesis tip. Full selected path uses existing exact
prefix20+u64 index → block hash and prefix21+hash → u64 index, highest
prefix22, and one isolated marker prefix28,1. No UTXO keys or full block
body copies. Marker `KBIBDARC` commits independent catalogue/source/
generation/archival source, tip's original ID, declared UTXO/sequence/
body roots, header/body content digests, selected path digest and
ordered digest of every selected header/body and declared commitment.
They are original archival commitments, not recomputed active UTXOs.

`prepare` accepts a private prior projection and a source-pinned intent,
rechecks exact before state and revision; independently computes actual
old and new selected-chain traversal. The intent's common ancestor,
removed IDs (tip backwards) and added IDs (ancestor forwards) must
exactly match original source index, including same-root siblings.
No caller supplies authoritative body/UTXO state or branch selection;
only explicitly selects an already known archival target for diagnostics.
Compute the complete physical key/value difference, encode one actual
existing `journal.encode_frame` per multi-header transition, and compare
its entire after-image to independent canonical source rebuild. The
private plan exposes diagnostic bytes only, no commit/publish/FS API.

`review_replay` accepts the same exact archive and explicit expected
ordered batch intent manifest, initial tip, immutable checkpoint bytes and
WAL bytes. Rebuild all expected batch frames independently; compare full
WAL exactly before existing `journal.replay`, require complete expected
number/revision, no incomplete tail, exact consumed bytes and exact
final image. Torn, partial, even complete earlier-prefix journals fail
closed for the full intended batch set rather than being authorized.
Prior underlying WAL replay can recover earlier complete revisions for
**diagnosis only**; it never creates a fully authorized Recovered until
the entire expected manifest completes. Private result explicitly false
for current admission. Bounded 32 removed+added headers per frame, eight
frames, existing 256-row snapshot and 128-side-row bounds, 2MiB review
WAL and 64KiB base. No production-scale claims.

Real archived transitions [211,212,214,216,217,219,220,221,214] contain
15 removed and 17 added selected headers, including 211→212 two removals
and three additions across common203; two same-root sibling transitions;
221→214 six removals and four additions. Unlike prior `active.blood`
projecting only an active selected tip and UTXO differences, this is a
separate full selected-header map at each revision, one atomic frame
per path batch with exact independent header/body provenance.

## Current negative: actual sealed local TN10 View, not archive

`kaspa.tn10_ibd_current_batch.review(View,Pins,IDs,projection_cp,projection_wal)`
uses the existing private read-only native startup View, exact generation,
catalogue and lifecycle digest, `candidate` local known-status as the
only status source, and previous `kaspa.tn10_commit_gate.genesis_pair`,
`bind` and `prepare_current` for each candidate. Every member must exist
in the same genuine source roster, have missing authenticated status,
and preserve exact body isolation status / declared roots / bound body
content digest / selected-parent identity / write barriers. IDs must be
unique and strictly source-row ordered; this order is **not** itself
an independently authenticated IBD selected chain. Malformed, duplicate,
reordered, unknown, stale or mismatched generation/base rejects entire
request. The private preceding single-candidate gate has no current
plan issuer; the new batch review likewise emits no plan or WAL, only
ordered negative receipts, deterministic scope/roster digest and explicit
false stateWritten/currentAdmissionAllowed/planIssued. Configured genesis
is still the only locally known authenticated body. No archive used in
this path.

`overlay.py` adds only the read-only `ibd-batch-review GEN CAT LIFE ID...`
command and dependency to the existing disposable combined native stage
with exact previous commit gate. `verify_current.py` is the independent
actual current-capture24 command test harness (5 exact captured bodies,
including previous two ordinary 102/48-input bodies, proper subset,
reordered/duplicate/unknown/stale controls, exact receipt and all 70
existing native state file checksums). Execution evidence is separate
from archival proof. Do not infer that current command has been tested
from a source typecheck; see current verification receipt if generated.

## Reproduce archived portion

    python3 verify_archive.py --source /hydrated/original/rusty-kaspa \
      --upstream /exact/stable-v2.3.0

Checks exact previous source fingerprints and prior public source
receipts. Prior verified oracle prefix computes complete original
catalogue bytes independently (no writes or external fetch). Exact
original pinned Rust traversal manager `calculate_chain_path` compiled
and executes using typed original selected-parent list store double;
264 actual path-order differentials. No claim real Rust consensus tree
or database execution. Python independently constructs all eight
physical header projection images and actual WAL physical frames,
compares native source receipts. Source-only scratch package, no large
full-node/archival consensus rebuild. `VERIFICATION-ARCHIVE.txt` logs
actual check/lint, VM/native counts, exact images/frame/WAL bytes and
atomic replay prefix checks. Pure VM only rejects malformed catalogue;
full eight-transition positive and native replay tests execute in Blood
native engine. Not an independently running TN10 node and not a parity
score change by itself.

## Actual current native result (separate from archival positive)

Shared native IBD body-progression release includes the exact frozen
current-only batch overlay, binary SHA-256
`80133f1cdcbff11dfebe188d420eabebbd9312a49a9dbf7cf7e2145b5c55e50e`.
Combined earlier source check passed, current module lint zero.
`verify_preflight.py` independently reproduced five actual prior
single-candidate receipts byte-for-byte on the previous verified binary,
not the new batch. Then `verify_current.py` executed **9/9 actual native
subprocess tests** against a new private copy of the same 70-file genuine
capture24 store. All 70 files unchanged after every invocation; original
store unchanged. Complete five-row batch plus two-row subset and repeat
produced exact independently reconstructed ordered receipt pins. Rows
9/11 reported MissingSelected; rows17/19/21 MissingParent. Each body
isolated, current local known status false. Six reordered, duplicate,
unknown trailing candidate and stale generation/catalogue/lifecycle
requests refused code2 without any result. Five-row receipt
`ab4f6ebefdc6a2198460fdb5a13da01b3023482ccd01459348c55cd61f2d4895`;
two-row subset
`3ba1d83d3948ffca4f0c78257e21f2e59aaebc47ec790ecc70db635ee1dfc9e3`.
No current plan or state write; this is a batch gate refusing missing
real predecessor/history authority, not ordinary TN10 sync or a
successful state import. See `VERIFICATION-CURRENT.json`.
