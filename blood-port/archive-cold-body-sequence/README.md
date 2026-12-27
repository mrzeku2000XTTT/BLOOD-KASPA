# Real archived block body plus KIP21 sequence preflight

Adds actual sequence commitment recomputation to the previously checked
native archive body preflight, retaining its actual source acceptance
activity privately. It does **not** replace or duplicate the native
transaction, GHOSTDAG, sequence or physical commit engine.

The exact earlier source stage is verified first. A small deterministic
private-body overlay changes only the staged private body result:
while the previous body engine already compares each native source
acceptance receipt ordinal/transaction ID/full hash to its genuine
source transaction, it now retains the same ordered coinbase/ordinary
accepted activity, actual source miner payload and blue work, and
the actual parsed candidate timestamp, blue score and DAA score.
The earlier public body report/semantics remain unchanged and its
entire native regression is rerun.

bind_cold_sequence consumes the existing native source-qualified
row657 accepted branch and a genuine reopened archive state image.
It repeats the previous original qualification and cross-checks exact
selected ID, physical UTXO digest/count/root, prior sequence and active
SMT root. All active lane keys/tips/scores match the actual persisted
typed lane versions, leaf update index, root cell and metadata
(shortcut/payload/count/depth). An arbitrary root, caller receipt,
or mutated body/image cannot substitute for this binding.

cold_block_sequence_preflight re-runs the existing actual cold joined
header+body preflight, which checked the real original Merkle body,
signed transaction execution, source fees, own signatures, UTXO root
and miner reward. It reuses the existing native KIP21 active-sequence
engine on the retained actual validated acceptance activity with the
reauthenticated original row657 branch. It checks full original
required commitment, block/selected identities, accepted activity
count, active lanes root, payload/context and exact original shortcut.
The new opaque combined report records sequence_recomputed=true;
actual_state_write=false and current_admission=false remain absolute.
Even an authentic sealed result cannot request a write.

## Actual original 660/661 sibling comparison

Both real original children are independently recomputed from the same
actual accepted source657 (coinbase and ordinary accepted transaction).
They update both active lanes and produce the exact original KIP21
commitment:

794e4492bddd0f2f3b057ea44ae8d5a9049f863444a0242b8cc49df50a27984e

Their own timestamps really differ:
- block660: 1231007188537
- block661: 1231007189080

The original mergeset context uses **selected parent657's timestamp**
1231007186115, with actual child DAA and blue scores. Consequently
the distinct siblings have equal context, activity and sequence
commitments. The existing body engine independently verified distinct
header/body identities, signatures and complete 1,102-UTXO state;
the new engine also reproduces exact sequence state and lane updates.
It does not treat the equal sequence/root as permission to substitute
one sibling body for another. Prior body cross-swap controls still
pass. New controls refuse a wrong physical image, altered predecessor
state or metadata, corrupted/missing accepted activity, wrong transaction
order, false body/sequence/block binding, and stale branch context.

The independent oracle computes actual original parent transaction IDs,
original domain-separated activity leaf hashes and lane keys/tips,
selected-parent timestamp mergeset context, real source miner payload
leaf, complete canonical lane root and final sequence fold. No native
output from the new code is used. Previous exact original row657 lane
map and shortcut pins are reused from the separately verified original
SMT reference, which had executed the pinned Rust methods; this pass
does not freshly compile Rust source. Both original child header
sequence values must independently match the newly derived oracle.

## Reproduction

Use the prior archive-cold-body-preflight verified work directory,
original materialized archive source, Blood0.0.22 with native LLVM/Clang,
Python3 and Linux isolated user/network/PID namespaces.

    python3 verify.py --prior /path/to/prior-body-verified-work \
      --work /new/private/test --source /path/to/materialized-source \
      --blood /path/to/blood --receipt /path/to/report.json

Only the checksum-pinned previous staged source and public fixture
inputs are copied, not its compiled binaries or database. The native
sealed writer creates the exact two physical images again. Native
previous body regression and the new sequence preflight run in
separate processes, retaining byte-identical persisted images.
Pure receipt shape VM/native and full native checks, check/lint zero.

Original public Custom450 explicitly skips proof of work. This is
actual archived signature/state/reward/sequence evidence only, not
current-network consensus admission, synchronization, actual
status or physical state write. No public peers, mining, funds,
signing, or private keys.
