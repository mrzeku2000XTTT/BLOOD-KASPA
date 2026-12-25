# Joint native TN10 input-dependency and commit-preparation refusal

This is the next integration of the independently verified read-only
transaction roster and commit-preparation modules into one native
command, using the same sealed reopened startup View and current
candidate. It preserves existing TN10 protocol, the pinned official
v2.3.0 reference and every previous state authority gate.

`--offline-acquire PREFIX ROSTER SHA tx-commit-review BLOCK_ID`
accepts the ID alone. It invokes the authentic frozen transaction
context review and the authentic frozen commit gate, binds both to
identical candidate, source, generation, catalog, lifecycle, declared
accepted-past root, body digest and ordered transaction identities.
The storage gate's deterministic local empty-genesis review projection
is computed in memory. Its exact checkpoint/WAL digests are reported,
never interpreted as authenticated current state, never written.
Only if both components agree and actual commit preparation refuses
current authority does the query return a diagnostic.

The complete exact input roster includes each consumer's body ordinal,
input ordinal, transaction ID, full hash, previous transaction ID and
u32 output index. A domain-separated SHA-256 receipt binds that ordered
roster to candidate identity, generation, catalog, lifecycle, declared
root, and exact body digest using fixed little-endian integer widths.
No user-supplied balance, root, proof flags or roster substitutes.
Separate candidate IDs remain separate receipts even in the same
generation. No plan can be issued, no state activation, acceptance,
authenticity or sync can be inferred.

`overlay.py` installs frozen dependencies into an existing disposable
proof-progression + DAG context native workspace, retaining the prior
candidate, locator, request/terminal/progression, tx-context and
commit-prepare commands. Exact prerequisite source SHA-256 is verified.
No existing repository source modified. To reproduce, stage the prior
verified combined proof/DAG workspace, then:

    python3 -B overlay.py /temporary/staged/workspace
    cd /temporary/staged/workspace
    blood check native-acquire
    blood build kaspa.tn10_native_node.main --release -o /tmp/joint-node

Run the independent runtime verifier against prior reviewed actual
capture24 generation, not a simulated ledger:

    python3 -B verify.py /tmp/joint-node /path/to/verified/capture24 /path/to/hydrated-source

The verifier copies 70 persisted files into a disposable directory,
uses two genuine nonempty bodies (102 and 48 input occurrences),
rederives independent header/body/input bytes and full ordered receipt
including exact genesis review projection bytes, and checks every
file SHA before and after every subprocess. This is offline and
read-only; no private keys, funds, public peers, mining, mainnet,
or fabricated previous-output state.
