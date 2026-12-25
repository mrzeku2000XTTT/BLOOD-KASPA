# Candidate-bound literal-loopback pruning proof progression 

Compose the audited native proof transport with the real current candidate's
read-only proof progression. The new entry point expects a local port and
an explicit reference or replay-fixture mode. Arbitrary URLs/hostnames and
caller-provided proof-point hashes are not accepted. A local-genesis diagnostic
uses only the independently sealed configured genesis point and is never
allowed to stand in for the current candidate's declared pruning point.

The entry point reopens the exact persisted generation, lifecycle, roster
and locator after the bounded I/O operation. If any identity or authority
changed it refuses before returning a successful diagnostic receipt. A
completed wire-level receipt is not accepted as consensus history and cannot
authorize any write, follow-on trusted/Smt/UTXO request, or sync status.

The integrated native reference test passed. See `verified-official-reference.json` for the actual native executable digest, local proof and current-candidate refusal, official v2.3.0 reference process witnesses, and isolated network proof. The compiled Blood node received all 251 proof chunks over real loopback gRPC, and all 70 copied durable state files remained byte-identical. It did not adopt the official local genesis proof as current history. The independent adversarial replay regression is a separate evidence gate.

The overlay installs the exact checked transport client helpers into a
standalone production library and reuses the current node's exact prior gRPC
sources. It does **not** copy the fixture server or embed its captured proof
frames. Explicit modes:

```text
node --offline-acquire PREFIX ROSTER SHA loopback-proof-progression LOOKAHEAD_PIN LOCATOR SHA PORT MODE
MODE = reference-current | reference-genesis-diagnostic | fixture-current | fixture-genesis-diagnostic
```

Only the literal address 127.0.0.1 and TCP ports 1024–65535 are allowed. The
transport enforces protocol version 11, Testnet 10 network tag, selected
reference or explicit replay-fixture agent profile, route ID, message and
aggregate byte bounds, and deadline. These labels are protocol metadata,
not cryptographic remote identity authentication. The receipt is checked
through the existing current authority gate; no state import or consensus
adoption is indicated.

See `test.sh` for the full local-only reproduction with the verified
combined base source stage, transport stage and separate native fixture
server. The regression uses a new network/PID namespace with only the
loopback interface and disposable copies of the two archived generations;
it tests legitimate genesis proof replay, wrong current point, wrong
network/version, preflight stale authority, and coherent stale-generation
replacement after the request begins. The consumer must not embed any
captured proof response bytes. All positive receipts are explicitly
limited to a diagnostic, not current history authority.
