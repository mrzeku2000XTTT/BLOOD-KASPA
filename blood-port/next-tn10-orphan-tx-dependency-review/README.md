# TN10 provisional orphan transaction dependency review

Pinned v2.3.0 mining Mempool::get_unorphaned_transactions_after_accepted_transaction:
walk actual accepted producer outputs by index, use orphan outpoint
owner index for exact input match, fill only missing entries with
value/script/output's covenant and UNACCEPTED_DAA_SCORE (u64::MAX),
false coinbase. All inputs populated means is_verifiable, not fully
populated context nor signature-valid. Then remove orphan itself
without descendants, check already-accepted and replacement policy;
manager performs later contextual/signature validation. Low/P2P
priority infers RBF Allowed; High/RPC infers RBF Forbidden. Actual
reference method and is_verifiable/RBF mapping compiled with typed
stateless input/outpoint/entry fixtures; the mocked unorphan call
only removes a row and yields revalidation candidate, not acceptance.
Exact underlying Rust source/order/pins retained.

Existing Blood draft dependency graph and fixture-root mempool
do not populate exact per-output provisional inputs. This separate
source-bound diagnostic consumes earlier opaque completed relay
receipts. Candidate roster/priority and producer acceptance are
explicitly reported, not independent current status. Initial slots
unpopulated because availability is unknown, not proven missing.
Actual canonical TxWitness content only, bound to same sealed local
genesis and scope generation/source/lifecycle/protocol. Exact producer
id and full witness, actual input outpoint and corresponding output
value/script/index; output marker u64::MAX and false coinbase. No
covenant support in existing subset. Bound 128 candidate rows,
128 inputs/outputs and 2MiB total canonical content. Unique candidate
IDs and owner outpoints, duplicate/conflicting witnesses refuse.
Out-of-range exact producer outpoint refuses; prior filled slots
never overwritten. On complete slots, return revalidation candidate
with explicit unacceptance/RBF/context/signature prerequisites,
admitted false. Never automatically notify descendant: a separate
reported producer event with genuine exact content is necessary.
Repeating original producer doesn't schedule twice. All current
mempool/missing UTXO/producer acceptance/authenticated provisional
UTXOs/admission/announcement flags remain false.

Genuine complete archive data: row37 ordinal1 consumes row21
ordinal2 output0 and row21 ordinal1 output0. Subsequent row62
ordinal2 (88 inputs) consumes row37 ordinal1 output1. Original
canonical signed words, tx IDs/full hashes independently calculated
from verified archive; original protobuf envelopes reconstructed.
No newly captured peer traffic. Actual Rust eight deterministic
reference events prove first parent fills one slot, second schedules
exact child, reverse order equivalent, descendants stay unfilled
until separate producer notification and then only one of 88 fills,
unrelated/repeated producer does not schedule. Four producer/child
transactions plus one unrelated genuine signed ordinary v0.

5/5 actual Blood VM pure tests, 6/6 native release including the
88-input descendant; static check/lint zero, two expected external
opaque struct forgery compiler refusals. 41 vectors, 106 staged
source pins. Reproduce vectors.py from restored port root and exact
pinned upstream + Rust1.95.0, stage.py with BLOOD_RESTORED_PORT_ROOT
and empty temporary directory; Blood check/lint, VM -k pure, native
release tests orphantx. No external peer, signing, funds, current
mempool acceptance, state writes, broadcasts, mining or mainnet.
