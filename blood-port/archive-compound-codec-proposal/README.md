# Restricted archive unsigned relay codec and original root-group proposal

This is a small source patch proposal to the existing wallet owner plus a
verified lightweight codec component. It does not materialize compound
transactions in the root planner and does not create provisional UTXOs,
signatures, live authority, a mempool entry, RPC submission, or root mutation.
No network, funds or keys. Do not advertise completed compound transaction
support.

## Verified codec portion

The existing common transaction preimage writer and body parser now have
explicit named archive-unsigned-relay-only wrappers in the proposal; their
generic public entry points still hold exactly the prior 128 input/output
cap. No generic caller-provided capacity, no new serialization protocol.
The narrow profile accepts 1..446 v0 inputs, native subnet, no payload/fees
authority, locktime/gas/sequence zero, empty signature scripts, sigops=1,
budget=0; exactly one standard 34-byte Schnorr P2PK script, no covenant,
nonzero bounded output amount and declared storage mass <=500k; all input
outpoints unique within the shape. Dedicated raw cap24KiB, variable
script/payload bounds tightened before parsing and exact canonical
roundtrip. Original ID and full-hash domains use the same existing BLAKE2b
owner and shared writer. The narrow codec alone proves only the shape and
hash, never actual archive availability, economics or signatures.

The pure reusable ordered source-group shape guard validates the exact
446-sized nonfinal partition, max19 groups/max8192 original keys, count
equality, and global input outpoint uniqueness across groups. Distinct
indices under a shared txid are accepted. Duplicate first-group keys at
the next group's boundary and duplicate keys within a group both refuse.
These are shape tests, not historical root proofs.

The only executed stage was txcodec/body/merkle plus existing dependencies,
without the full node or wallet workspace. Source check and lint0, txcodec
4 VM/9 native release, body3 VM/8 native release passed. The restricted
writer/parser accepted 446 and refused 447; the generic path accepted
128 and refused a 129-input canonical relay. Malformed witness, duplicate
outpoint, script, version, extra data, multiple outputs, excessive declared
mass, and oversize raw controls refused. Five independent source-derived
synthetic v0 canonical byte SHA, TxID and full hash vectors matched (1,
128, 129, 446 storage mass123, 446 storage mass0). At actual 446 shape,
23,752 canonical bytes or 23,760 with nonzero storage mass. These are
synthetic codec vectors, not real original signed transactions or spendable
amounts. No Rust executable comparison performed.

## Not compiled/executed: rooted wallet proposal

Two appended wallet-plan source files propose a typed original-only stage
roster binding. They reuse existing opaque Eligible and same_root checks,
existing actual maturity/watched P2PK filtering, and the verified shared
global unique input group shape guard. All original keys must be proved in
the existing <=128 proof chunks, with exact root/scope/count/order and
record/preexisting eligibility equality. No change to availability proof's
existing cap or authority. Each returned input remains a record from the
actual original sealed archive, not an in-memory successor UTXO. Grouped
source count/row/root/amount and readonly typed grouped records only.

Included proposed wallet-plan tests specify an actual 447-input roster
from original historical row5000 in groups446+1, existing direct >128
proof refusal, exact preserved input order/records/total/root, cross-group
duplicate, invalid 447-single-group, unknown key and wrong root refusal.
These tests are NOT executed/compiled; full-wallet staging intentionally
omitted due shared disk pressure. The pure shared source-group guard
tests were independently compiled and passed in the tiny codec stage.
The root must review and run the two proposed wallet tests from the actual
integrated owner before making root-proof claims.

## Next gate

Do not wire this specialized profile into generic RPC/body/mempool ingress.
Subsequent work must materialize original verified source groups through
the restricted common codec, bind canonical output0 and provisional
UNACCEPTED_DAA_SCORE provenance in a separate private in-memory dependency
layer, independently prove exact historical serialized mass and current SDK
fee/mass semantics and reuse graph conflict/cycle guards. Never insert a
provisional output into sealed historical accepted-past evidence. Keep the
existing <=128 PSKB/native wallet CLI paths until that gate passes.
