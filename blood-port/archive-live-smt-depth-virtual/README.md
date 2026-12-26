# Same-running archived SMT, contextual depth and virtual selected-chain gate

This is one native archival integration over the independently frozen
`archive-live-smt-ibd-state-loopback` and `archive-live-contextual-depth`
source packages. No previous package or producer implementation is edited.
The added virtual gate preserves the **same existing full archived replay
History** inside its opaque Complete object. There is no new transaction
engine, second full replay, alternate journal, public peer, current
accepted state, live funds or state activation.

The original source is the pinned Custom450 **skip-PoW** original archive;
the new native h2c connection is an isolated original archival witness
transfer, not a captured old historical peer or current Testnet-10 feed.
The prior SMT flow receives the actual 459 application envelopes
(456 original proof/trusted/UTXO/body envelopes plus the three KIP21
request/response/Done envelopes), validates the actual received SMT root,
shortcut and proof bytes, and projects exactly the old 456 envelope vector.
The prior archived body/UTXO proof and retained header context run once.
Before the existing archival journal writer, apply the same mandatory
contextual depth gate and a new archived virtual sink/path gate. The
consumer's sealed Review and actual raw vector remain in that same running
native process. No replayed transcript file is passed to it.

## Contextual depth

Actual full trusted overlap: six original anticone rows
204,205,207,208,210,209. They do not pass new ordinary point206 future
precheck; they are already trusted data, not newly processed as ordinary.
109 real new original rows have at least one DAG-future parent;
212,214,216,217,218 have a future parent but their selected chain
excludes point206. Under the explicitly bound archival processing
point206, the 109 new depth and finality results are ORIGIN, not a valid
status grant. The actual selected chain point206→high320 has 42 vertices.
The previous exact range receipt and current missing-pruning-authority
negative tests remain unchanged.

## Virtual reference selection and fork path

Pinned Rusty Kaspa v2.3.0 commit
`2607c4629fe3eddad4e957247c6955358fc96e04`,
`consensus/src/pipeline/virtual_processor/processor.rs`
(`virtual_finality_point`, `resolve_virtual`, `sink_search_algorithm`) and
`consensus/src/processes/traversal_manager.rs::calculate_chain_path`.
The source oracle pins the exact files; it does not claim compiled Rust
runtime differential. All selected ancestry/work/hash and parent data
cross-match the already verified archival header/context and body History.

The virtual exercise uses the **original topologically ordered archive
prefix**, not order of the received antipast wire stream, and a named
proof-point206 archived processing model. It uses the actual archive
state snapshots available for each original row211..320, and the existing
proof-derived low206 state as initial selected sink; no arbitrary caller
certificate/status boolean. Missing a required sealed candidate snapshot
fails closed, rather than inventing a disqualification. This is not an
observed historical node's active virtual state or live processing policy.

* Every possible virtual blue score in this retained 321-vertex prefix is
  at most321. Point206 has blue score204, and the archive finality depth
  is200. The entire prefix is below the required point score+distance,
  so `virtual_finality_point` clamps to the supplied proof point206; it
  isn't guessed from a singleton previous virtual parent.
* Incrementally derive actual structural tips and filter those outside
  point/finality's DAG future. Max blue-work/hash heap candidate selection
  checks selected-chain finality before falling back to undominated
  direct parents in the point's DAG future. Separately the Python
  oracle enumerates all ancestors of eligible tips, proving the same
  maximal snapshot-backed selected-chain candidate. Remaining candidate
  order is descending; the observed original range's merge roots are
  ORIGIN, so filtering-root work is zero. General virtual-parent selection,
  random diversity, red filter and runtime UTXO-disqualification
  remain distinct operations.
* The Rust traversal-style removal order (old tip backwards, excluding
  common) and addition order (common child forwards) are applied to a
  projected chain and independently compared to the actual checked
  History chain. Every successful sink's archived UTXO root, sequence
  and complete snapshot count are part of the oracle receipt.
* A real archive-prefix edge case is original row319: it has proof-backed
  body/state in the independently verified local complement but is not in
  high320's received antipast. It can be the reference sink at prefix319
  (and is removed in the final reorg to320). The gate verifies canonical
  complete-prefix ancestry and sealed snapshot, explicitly rejects classifying
  it as received, and allows exactly that one verified local-complement-only
  sink observation in this archived witness. It does not widen the previous
  scoped received-ancestry API or grant a current state.
* 110 prefix decisions: 79 sink changes, 31 unchanged, 54 nonempty old
  suffix removals, 5 finality-driven heap fallbacks, 4 filtered tip
  observations. Final selected sink 320. Largest observed **original
  topology reference-model** reorg 256→257 crosses common241, removes
  [256,253,250,247,243], adds [246,249,252,254,257].
* Reuse the existing exact reversible `archive_history.state_diff`
  on that real original fork's already validated 292→295 row states:
  26 removes, 29 adds (17 same-key changed records included as remove
  plus add); reverse29/26. Existing native diff applies and reverts
  both MuHash-rooted states. No 110 intermediate state writes and no
  new actual Rust virtual-store status; only the prior original archive
  206→320 journal is committed. The original source is all blue.

## Reproduce

Blood 0.0.22, configured native clang/LLVM19.1.7, Python 3, protoc,
Linux user/PID/network namespace support. Run `./test.sh` with ample
scratch disk. Existing absent-only verified materializers restore
original header source and exact typed original state receipts. The
independent Python oracle uses original canonical source and independently
computed typed state records from earlier packages; no runtime Blood
output and no generated substitute wire. Exact stage checks frozen
dependency catalogs, adds the small staged overlay, and keeps every
previous source file intact. Current missing-pruning-authority negative
is exercised VM/native; external safety probes reject direct creation of
the state or current handles, sealed fields and private virtual join.
The new native runtime checks exact previously observed raw wire, actual
same-PID gate markers, original proof/UTXO journal physical bytes and
absence of significant raw/hex remote envelopes from executable and
consumer files. Public artifact stores the new compact verification receipt
rather than duplicating identical prior observed raw events. No live
admission, active current state write, or two-independent-store atomicity
claim.
