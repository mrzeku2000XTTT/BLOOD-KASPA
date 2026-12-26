# Actual archived virtual-milestone durable reorg

This is a source-only, additive **scope4** archived state adapter in the
previously frozen `archive-live-smt-depth-virtual` 459-envelope same-running
native loopback client. The proof/trusted/UTXO/SMT/ordinary transfer,
cryptographic checks, actual original complete-body replay, retained depth
and virtual selected-sink/path gates are reused. The existing opaque
Complete now additionally retains the very same already checked archive
IBD Proof; it does not rerun a second transaction engine.

A successful isolated v11 native stream verifies actual received KIP21
SMT and byte-exact earlier ordinary evidence, exact archive-only contextual
depth and virtual reference receipts. Only then the private live handoff
builds and writes the fixed durable milestone route below. This uses
authentic original source snapshots (Custom450 **skip-PoW**); it is not an
actual past node's observed virtual database, admission of current blocks,
public peer synchronization or live funds.

| Revision | Original selected tip | Canonical UTXOs |
|---|---:|---:|
| 0 | 206 | 198 |
| 1 | 256 | 292 |
| 2 | 257 | 295 |
| 3 | 319 | 421 |
| 4 | 320 | 422 |

These are five representative milestones from the previous independent
110 original-prefix virtual decisions, not 110 persisted virtual DB events.
The genuine original reference fork 256→257 has selected common241:
remove old [256,253,250,247,243] and add [246,249,252,254,257]. Its already
proved reversible state transition removes26 and adds29 canonical records.
The last sibling 319→320 crosses common316, removes319/adds320, and root
moves exactly from 421 to422 canonical UTXOs; original row319 came from the
verified local complement, **not** the received high320 antipast. Every
intermediate target is cross-bound to the actual full verified archival
History, canonical selected path, rooted snapshot and checkpoint receipt.
The fixed route is forward-only, without simulated physical historical
undo. The previous logical inverse state diff proof remains exact.

## Existing storage and authority

The original 16-shard engine's private witness sealer and existing
`initial/make/initialize/commit/reopen/load/Stage` primitives are reused:
same physical key/value encoding, `KBBSH001` marker bytes, immutable
`KBBREDO1` snapshot/WAL files, root verification, stable object-before-pointer
publication. The only scope4 parser/transition additions are fixed
revision↔row pairs above, initial206 and consecutive fixed successor pairs.
Prior scopes1/2/3 are unchanged. Valid scope3 cannot be reopened as scope4.

`virtual_milestones(Proof,IbdRange)` is the only opaque archive-milestone
witness constructor. It requires exact actual archived proof receipt and
the actual already verified typed endpoint range, then obtains and seals
the three intermediate **complete original checkpoint** states with
pinned roots. A caller-supplied target list, roots, selected-chain
status flags, current point or unverified records cannot authorize this
route. Its public capability is limited to those historical archive
checkpoints; it does not by itself prove a new live SMT exchange. The
private same-running client separately requires the actual typed SMT,
whole, depth and virtual gates before any scope4 write. It cannot issue
current-state authority, and an external package cannot forge its private
milestone/current handle, retained Proof, or call the private witness sealer.

After initializing/resuming a prefix, every successful commit is verified
against exact active pointer, image bytes and MuHash derived from reopened
physical records. Cold `milestone_reopen` verifies all committed generation
manifests and every shard (including predecessors, not merely immediate
previous), using an independently rebuilt deterministic plan. Orphan
stable objects without a corresponding active pointer cannot substitute
for committed state. Path receipt domain `KBVMAP01` includes the ordered
full original selected chain with row and canonical hash; the selected
tip and root are in each physical marker and the chain/path receipt is
recomputed from the exact original typed proof on reopen. This is not a
new separately persisted physical forward/reverse map or claim of atomicity
with proof-store publication; the full-chain-map work is separate.

## Supervised crash/restart fixture

Use Blood 0.0.22, configured clang/LLVM19.1.7, Python 3/protoc and Linux
user/PID/network namespace isolation. Run `./test.sh` with scratch disk.
The existing absent-only materializers recover exact original header and
typed state source. The new independent oracle and native process harness
live in `archive-live-intermediate-reorg-oracle`; they derive expected
physical bytes from original exact row data, not from the new Blood
output. Stage verifies all frozen prior source ledgers, changes only
temporary copies, builds the new client and unchanged producer, and runs
the actual isolated 459-envelope flow. No incoming transcript file is
provided to either client as a substitute for transport.

The optional existing lab client argument `--pause-reorg` is accepted
only in full archive witness mode (after `--archive-skip-pow-only`).
The private writer has already checked actual SMT/depth/virtual identities
and committed g0/g1. It stages exactly the first two immutable g2 redo
objects while retaining g1 active, checks that g1 remains unchanged,
emits the exact g1 `LIVE VIRTUAL DURABLE BARRIER` and blocks on stdin.
It cannot proceed to g2 even if stdin closes. A genuine controlled
SIGKILL at the barrier and fresh 459 receive rebind all proof/source and
resume to exact g4; cold repeat is exact idempotence. The prior depth
and virtual output markers are emitted when the handoff returns normally,
not before this barrier. Final `LIVE MILESTONES` lists all five exact
verified path/state revision receipts.

No runtime-valid/finalized/current status is granted. Existing
proof evidence may be separately persisted before any scope4 state
operation; the two stores are not an atomic database.
