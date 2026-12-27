# Cold original body and signed-state acceptance preflight

This is an actual archived native block acceptance **preflight** using
the existing cold joined readiness, canonical body isolation, original
transaction validation, indexed UTXO and MuHash state engine, and
coinbase reward accounting. It is not a separately simulated checklist,
public receipt permit, newly introduced state writer, or generic live
consensus pipeline. Original reference Rusty Kaspa v2.3.0
2607c4629fe3eddad4e957247c6955358fc96e04; actual public Custom450
archive explicitly skipped proof of work.

## Actual preflight

cold_block_preflight consumes the opaque previous cold point context
and actual reopened physical archive image, raw header source, raw
readiness claims, and the actual canonical parent and own candidate
block header/transaction bytes. It re-runs the previous native joined
readiness (original selected-parent, ordered merge, and exact pointed
pruning history) before processing any body. Only the known singleton
selected source 657 -> 660 or 657 -> 661 is available in this scope.

The raw original headers are authenticated against the exact earlier
complete source pin and the corresponding canonical block hashes.
The actual first parent, header pruning point, UTXO and sequence
commitments must agree. Both actual body records are subjected to the
existing canonical body isolation/Merkle/transaction checks, exact
source coinbase payload context, and the existing narrow zero-locktime
profile. Complete persisted canonical UTXO rows are passed through the
previous original snapshot parser and existing indexed MuHash
bind_source. There is no external claimed root substitution.

The existing native accept_child engine revalidates actual parent
own spends, applies the selected source coinbase and accepted source
transactions, verifies actual candidate own signed spends against the
resulting UTXO state, and checks the true resulting root. The new
preflight compares the complete sorted resulting state digest and
count to the independent original pinned expected child state. A
separate checked reward calculation uses the actual source acceptance
receipt and native original coinbase reward method, checking both the
accounted reward value and its miner script against the genuine
child coinbase output.

The exact child sequence is matched against its original header pin;
this package does **not** recompute KIP21 sequence transitions anew
(sequence_recomputed_here=false). The existing prior archival sequence
and joint-store work remains separate. No actual storage or status
changes. Even the opaque positive preflight result unconditionally
refuses a state write.

## Genuine original sibling evidence

Native archived parent657 starts from the complete real 1,096-UTXO
physical image. The original siblings 660 and 661 independently pass
the complete above preflight. They have the same past UTXO/state and
sequence commitment, but **different body Merkle roots and block IDs**.
Each actual run verifies one selected-source ordinary signed spend,
one candidate own signed spend, exact fee1 sompi, original reward
44,000,000,001 sompi and complete resulting 1,102-UTXO state.
Both resulting state digest and MuHash root match independently
recorded original archive state exactly.

The existing narrowly scoped original sibling engine carries a fixed
original hash and merge-roster allowlist. The only source extension in
its **private staged copy** is the independently authenticated actual
new row661 header hash and its genuine singleton selected parent657;
row660 and all existing cases remain untouched. The source harness
verifies the exact prior stage ledger first, regenerates just five
genuine original header/body inputs (656,657,660,661,664), independently
matching their canonical header hashes, every transaction's original
full hash, and body Merkle commitments from the pinned public source.
No earlier source package is edited.

Fifteen actual pre-storage negative preflights include cross-swapping
the two genuine sibling bodies, tampered/empty/duplicate transaction
body, mismatched or modified header, wrong real predecessor body or
header, stale/corrupted persisted state, invalid header source,
false proposed point or merge claim, and genuine candidate664 with
missing source-state readiness. Both physical inputs remain byte
identical. Two positive opaque-result write requests refuse. Four pure
body bound controls exercise the VM and native engine.

## Reproduce

Use the previous archive-cold-joined-readiness verified work directory,
original materialized public archive source, Blood 0.0.22 with native
LLVM/Clang, Python 3 and Linux private user/network/PID namespaces:

    python3 verify.py --prior /path/to/verified-joined-work \
      --work /new/private/test --source /path/to/materialized-source \
      --blood /path/to/blood --receipt /path/to/report.json

Only the prior exact staged sources and public fixture inputs are
copied from the prior ledger; no compiler database, generated physical
state or previous executable is reused. The actual sealed writer is
re-executed and both original persisted images independently compared.
A fresh native process then executes the actual cold preflight above.
Source check/lint zero, pure VM/native and full native tests pass.
No full corpus re-execution, no new live node authority, public peers,
funds, signing, mining or secret keys. Existing original Rust source
reference and independently matched archive receipts are reused;
this package does not freshly compile original Rust code.
