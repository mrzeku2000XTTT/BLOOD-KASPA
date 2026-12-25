# Unified native readiness final verification

Final native Linux x86_64 Blood0.0.22 / LLVM19.1.7 executable SHA256
f51be6db4922a993c3e7a70b68a2669d938843361228517f6634da0e97781c98.
Checker PASS, native-node and native-acquire lint0, VM request-plan1/1,
native release actual local positive / current negative1/1. External
compiler refuses inaccessible lower state_view (unbound_name).
Independently verified storage gate and pruning-history gate source
and exact prior review receipt pins checked at staging.

Actual native read-only on copies of original exact persisted
24-header (70 files) and 32-header (109 files) source states, and newly
configured local genesis-only (2 files). All file bytes unchanged during
read-only, wrong lookahead pin and actual corrupted copied genesis
image rejected without further mutation. Local positive review pin
9cc84c2966bd205c7ea59304efa98cc03a41653263eaa8f0a295ef064d8d3aab
and independently verified pruning genesis pin
963eeee62c9863004d3dee469d7c4d00fd69c0a6ed216a835f9d5633b186d44d,
actual local root544eb3142c000f0ad2c76ac41f4222abbababed830eeafee4b6dc56b52d5cac0,
actual selected-history threshold432000, genuine configured genesis
empty state known review-only. Local-only current report absent.

Exact actual 24 current review
d1f07f478ad99b2df2b6ca3e9c7051714b7eaab53ba7056cee5e45079222d81a,
6 isolated bodies, 150 input references, target body isolated.
Exact actual 32 current review
53fd8e2ff747c827ba21d01aac574e1a28b3fbafdccb40944fd21ee50b39a026,
18 isolated bodies, 216 input references, target body still unavailable
at existing candidate bound. Both exact independent declared pruning,
accepted-past root and sequence identities match actual persisted source.
Actual full-window authority MissingCurrentPredecessorAuthority,
actual declared PP inspection MissingPoint (no proof invented),
current persistence-plan UnadoptedPruning. Empty configured genesis rows
do not satisfy current declared accepted-past root. All current import,
processing pruning, history/window, accepted-past, pruning snapshot
and active state write authority flags false.

Actual same-running integration verified again on new binary: isolated
local separate native producer with exact five original witness
responses, one actual opened epoch4 and PID7 g1→g7, exact same
d1f07f47… current readiness emitted while still dirty epoch4 **before
actual same-PID local read-only P2P/RPC bind**; true matching Pong, nine
known genesis peer reads, 13 exact independent RPC replies, empty
post-disconnect roster, only one final clean epoch4 marker
198d369359305cdd3cc3ef92ffaff087e5cc93dbf2dc2b8be2808547e25ef050,
all non-lifecycle files unchanged during serving. Actual second process
SIGKILL after durable g2, explicit recovery exact g2, no current
activation. No external/public peers, no fake synchronization.

Machine read-only and running receipts are separate JSON files. All
inputs are original independently pinned public capture witness data.
No claim of real current authenticated snapshot, full current history
or active state import. This is an implemented readiness boundary.
