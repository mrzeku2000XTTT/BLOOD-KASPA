# Actual evidence and reproduction results

Pinned official Blood 0.0.22 (#22a8a91f), private staged verified
Clang 19.1.7, offline source-only workspace, disk-backed TMPDIR,
no verdict cache. Prior packages unchanged, identical duplicate helper
source checks and staged manifest-only common dependency adjustments.

Final:
- `python generate.py --check`: independently verified actual ten
  prior public TN10 same-block identities, PoW, bodies and prior
  historical replay/plan fixtures, plus new source slot/coord review.
- `blood check`: passed.
- `blood test --engine vm -k "vm "`: **5/5 passed**.
- `blood test --engine native --dev --timeout 120`: **8/8 passed**.
- `blood test --engine native --release --timeout 120`: **8/8 passed**.
- `blood lint`: **0 findings**.

An initial VM run combining repeated full-body validation on larger
7-/14-transaction public blocks exceeded 67,108,864-byte runtime
work cap in two tests; the complete repeated body/slot case remains in
native suites. Actual header/body isolate+context-observation VM test
uses a smaller original coinbase-only public checkpoint fixture, and
VM also checks isolated exact selected public slot wire/ID/hash binding
without repeated full body isolation. No VM cap increased and no
assertion failure hidden. Initial preflight assertion expected the
wrong first missing checkpoint ID; corrected to original first scope ID.
Final all selected VM/native tests pass.

## Actual modern public block evidence (not accepted current state)

Immutable retained `source.json` SHA-256
`cf9c03a44a9e29a57fb7cf2bbedcca0abac54f91c4c97736abc2aeea1d80cc7f`.
Real source #0:
`8fd74661768b785833da64364a6091a2415d3c925c97a544f0c88ee9e0a33860`
committed 7 transactions, body root
`d2aa700551f43e135d702a93c301445bb56968a9ed7f5548978cef83dc988eb0`.
Actual source slot ordinal1 independently encoded protobuf SHA-256
`3fc0a6d8b122bc109baad901313c703ffcaeeeca7535d6f75c737111b0d9a60b`,
transaction ID
`e40b51e7e405464d4db19173afc6603a872a07d7494a181e62fc5b72a3dddffe`,
full transaction hash
`25661b51b12ccddd772d1e595a0037f6846f68551f4d936f8e56e9a8fc1823d3`.
Actual body-bound slot checker confirms source ID/source header DAA,
original nonzero ordinal, independently matching full hash/ID and
canonical bytes, then refuses modified wire, wrong full hash, incorrect
header DAA, invalid slot or wrong header's body. This actual public slot
is multi-input and not claimed standard supported contextual spend.

Actual public checkpoint #2 observed with genuine PoW and body
isolation succeeding (header result only fails at contextual
Unavailable/parent), known status absence => WaitingHeaders; externally
supplied known-body statuses still yield actual WaitingTrustedContext
due missing complete predecessor/window scope. Strict coordinator's
missing-context/evidence cases produce no private reviewed durable plan,
even if abstract external authority flags are true. Native attempt
through `execute_bound` on a negative-only mixed intent (real source and
checkpoint, unrelated historical UTXO predecessor) refuses actual
missing context, leaving both files byte-for-byte unchanged.
This is not a positive strict source-to-durable replay, and no full
current context is available in archive to claim one.

## Separate externally accepted historical scope

Genuine original linked public Schnorr signed historical v0 pair, source
corpus gzip SHA-256
`f372adb0ff1869fcd11f458ca1a034fe7f76c5d2ca9f0b699ae43e43307b1055`.
Original signatures unchanged; supplemented storage commitment and
externally asserted source order/complete context at synthetic later
checkpoints. Combined independent private plan digest
`e56e12825c3ada86d07b13b466e78b7394d8576b6df8f25dd27d63051fd284de`;
83-byte historical coordinator review digest
`dc771f2caa69844ad4ed2f7a5bb58ba0615499e62ddc36474cf8805b5189c9da`,
independently generated format and actual native match.
History-only mode checked-block list **empty**, all external authority
required, no conversion from unrelated diagnostics. Native actual
historical signed standard context and root replay creates real private
review and actual durable plan; strict-mode approval of historical-only
review refuses, wrong digest refuses, no disk mutation. Explicit proper
historical approval then commits exact reviewed state, clean reopen
matches independent full status and final root
`109d7191f87b214adbe8ab850a10126180b542ec8166239afd5db579cee2e4f3`.
Exact fresh-call replay retry with actual retained raw intent and
independent authority has same observed status and identical WAL.
Separate historical inverse review and approval restores prior root
`5ed0f9def527670e8f06c83e629cf34a70b3beb1f2c466180221a12c11c11b54`
at new persistent revision 2. Native adversarial wrong later root even
when externally supplied independent target and intent root/digest are
consistent fails actual second transaction's root comparison, with
neither physical file changed. All evidence explicitly OfflineClaimOnly,
no actual selected chain admission, full consensus or current network.
