# One-shot opt-in native TN10 proof transport

This is a separately staged path, distinct from the literal-loopback
command. It requires an explicit independently reviewed, SHA-pinned
allowlist of numeric endpoints and a separate affirmative one-proof
operator flag. All endpoint, exact request, current persisted source,
generation, locator and terminal preflight checks must succeed before
opening a socket. No arbitrary endpoint URL, hostname, IPv6, private IP
override, DNS, automatic discovery, generic RPC or follow-on request.

The transport uses the sealed public-proof policy and existing verified
v11 reference-proof exchange, with a forced literal-only HostLookup,
one selected numeric IPv4 endpoint at TN10 default port 16211, fixed
route71 request, one proof-only operation, and bounded elapsed and
aggregate proof-wire budgets. The ordinary reference protocol profile
must pass Version/network/Ready/ping checks. Replay fixture profiles are
not trusted on the public-capable path. A claimed ordinary Version agent
is protocol metadata, not cryptographic remote-authority proof.

After complete bounded receipt, independently reopen the same allowlist,
roster, locator, and persisted generation/lifecycle/candidate authority.
The existing terminal and proof-snapshot content gate must still bind
the exact requested proof. No trusted anticone, SMT, UTXO or state
admission is authorized. `reference-genesis-diagnostic` deliberately
requests only the separately configured, sealed local genesis point; it
can never substitute that proof for current history.

No public network attempt was performed to build this stage. Its
regressions will place a controlled synthetic accepted address on lo in a
fresh isolated network/PID namespace with no external routes. A genuine
independently pinned official reference running there is not a public
peer. Any future real public read-only attempt requires separate actual
operator authorization for the exact endpoint and invocation.

## Command and reproduction

```text
node --offline-acquire PREFIX ROSTER SHA public-proof-once LOOKAHEAD_PIN LOCATOR SHA ALLOWLIST SHA HOST PORT MODE --approve-one-proof-request
MODE = reference-current | reference-genesis-diagnostic
```

The production-capable command can only execute with an operator-provided
allowlist, its independent integrity pin and affirmative one-shot flag;
the test alias in the regression is **not** a recommended public peer
address. The existing verified literal-loopback wrapper still supplies
127.0.0.1 to the handshake's canonical connection-IP argument. This new
path passes the exact sealed selected IPv4 bytes instead, with identical
other handshake predicates, and forces LiteralLookup internally so
callers cannot substitute a DNS resolver. The budget caps proof-message
wire bytes and elapsed connect+proof-call time; it is not a claim to
account for all TCP/H2 framing overhead.

The verified base, proof-snapshot gate and strict discovery/allowlist
packages are pinned in the source overlay. `test.sh` uses independently
verified build stages, an official reference binary, the distinct
synthetic test fixture and two archival generations, and runs each test
only inside isolated loopback network/PID namespaces. It checks the
genuine controlled reference and the original localhost route, plus
independent endpoint/pre-socket/refusal/deadline tests. Commands do not
alter the user's node, wallet, keys, peers, history or mainnet.

## Result

The combined native run passed both genuine controlled-reference cases:
complete historical-genesis diagnostic (content gate passed, **current
authority refused**) and actual current-point mismatch (exit 2, no
receipt). Exactly one proof response per fresh official daemon; all 70
durable archived candidate-state files unchanged. The production-capable
connector did not contact any actual external peer. The original
literal-localhost path also passed unchanged on the new binary. See
`VERIFICATION.md`, `verified-controlled-reference.json`, and
`verified-preserved-loopback.json` for exact receipts, checksums and scope.
