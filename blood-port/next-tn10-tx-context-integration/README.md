# Exact TN10 authenticated-input acquisition requirements

This isolated experimental native Blood integration follows the project's
North Star on pinned stable Rusty Kaspa v2.3.0, commit
2607c4629fe3eddad4e957247c6955358fc96e04. A candidate's exact body
and declared accepted-past commitment do **not** prove spendable state.

`kaspa.tn10_tx_roster.review` independently recomputes the header ID,
canonical body/Merkle root and body isolation through the prior validators.
It then decodes every canonical transaction, derives transaction ID and
full hash, and enumerates every original input in body/input order.
It returns full 32-byte previous transaction ID and u32 output index,
consumer ordinal and input ordinal, consumer ID and full hash. Malformed
body, wrong identity, bounds and unsupported types refuse. Zero absolute
lock time needs no PMT/DAA; other locks explicitly require authenticated
header context. No fabricated median, DAA, amount or script is used.
Ordinary signature, relative sequence, maturity and economics are never
marked verified without the required actual state.

`sealed.blood` stages the `tx-context BLOCK_ID` read-only command into
the same native-acquire node as candidate review. It accepts an opaque
reopened startup View, delegates actual header and generation association
to its existing `startup.candidate` and catalog-admission gate, and
checks clean local genesis authority and absent current active state.
It obtains the same isolated canonical body from the sealed read-only
catalog, compares independently derived IDs, hashes, root, and every
input against the existing pipeline's exact body report. If the existing
251-header pinned producer/signature evidence adapter can actually
open that source, it may perform genuine original signature diagnostics
through its existing validation implementation; these are produced-output
proofs only. Smaller 24/32 captures lack that exact source authority and
must report unavailable rather than manufacturing context. Genesis
emptiness is never treated as absence in a candidate's accepted past.
All inputs remain unresolved for authenticated current accepted-past,
even when a producer or a known signature exists in the captured data.
All state, consensus qualification, spend and write gates remain false.

The upstream virtual processor's
`validate_transaction_in_utxo_context` queries exact previous outpoints
and refuses at the first missing UTXO before populated validation.
The independent compiled reference harness extracts that actual
source loop and checks first-miss behavior on an explicitly empty
fictional view; this is **not** a claim that the genuine public
transactions have no UTXOs. The acquisition roster intentionally reports
all unproven input requirements for current candidates, not only the
first unresolved input.

Run from this directory:

    python3 -B verify.py --upstream /path/to/pinned-rust-source --native

The small harness tests original pinned public canonical bodies and
independent Python exact identity/requirement parsing, with Rust compiled
lookup-prefix parity. It stages only the pure package file. To compile
the read-only native query, stage the preexisting candidate-review tree
from a hydrated exact source and include this adapter:

    python3 -B stage.py /path/to/hydrated-source /new/temporary/workspace
    cd /new/temporary/workspace
    blood check native-acquire
    blood build kaspa.tn10_native_node.main --release -o /tmp/tx-context-node

The runtime verifier takes the actual local capture24 state and receipt
from the existing `tn10-unified-capture24-runtime/verify.py` flow, copies
all verified state files into a new disposable directory, performs
read-only exact candidate queries and compares SHA-256 before and after.

    python3 -B runtime_verify.py /tmp/tx-context-node \
      /path/to/verified/capture24 /path/to/hydrated-source

No peers contacted, real funds involved, mining, signer, secrets, or
production acceptance. This is concrete acquisition bookkeeping on
authentic body observations, not an independent synchronized node.
