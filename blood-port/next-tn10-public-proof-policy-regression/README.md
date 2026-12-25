# Independent TN10 public-proof planning regression (offline)
 
North Star: genuine same-protocol Kaspa node in Blood, independently validating current history and state. This regression is a **pre-connection** safety gate for the next narrowly scoped proof transport milestone. No public DNS resolution, socket, peer, transaction, signature, funds, mining, or state admission occurred. The exact IP literals are inert fixtures, never contacted. An opaque offline endpoint plan is not operator approval, remote identity, permission to transmit or authority to import a pruning point. A future client must separately enforce all reviewed constraints throughout the actual transport.

## Independent oracle and cases
 
- Reference: official Rusty Kaspa v2.3.0 pinned commit `2607c4629fe3eddad4e957247c6955358fc96e04` (TN10; not TN14). `generate.py` checks SHA-256 of `messages.proto`, network configuration and parameters, verifies the three official TN10 DNS seed names and P2P port 16211. It uses Python's binary packer and independently executes protoc v3.13.0 against the pinned official protobuf schema. Exact canonical proof application request: `820300b00647` (route 71, field 48, no response route or payload); allowlist test pins come from Python SHA-256, not from the Blood policy's own output.
- 13 independently constructed malformed allowlists and 3 valid allowlists with pinned hashes; explicit independent digest mismatch and altered list failures.
- 30 boundary IPs over 15 non-public or reserved IPv4 ranges, checked both at plan selection and at allowlist intake even if an attacker recomputes the digest. Hostname, alternate textual IPv4, literal URI/userinfo, IPv6, IPv4-mapped/translated IPv6 and scoped addresses all denied.
- 60 distinct wrong application request byte sequences include all 48 other payload fields in the pinned schema and 12 malformed or noncanonical envelopes (wrong/missing routes, request+response route, nonempty payload, unrelated field, duplicate, alternate ordering/varint, trailing bytes and framed-prefix confusion). Canonical proof request passes; every other sequence rejects.
- Wrong network/suffix, protocol, P2P port, mode plus exact 1000–20000ms and 128–1048576-byte planning bounds. These are **plan** limits, not measured aggregate network-runtime enforcement.
- DNS fixtures: genuine seed-name policy, mixed public/loopback/link-local/IPv6 alias, duplicate address and /16 bucket, TTL cutoff, clocks before capture or review, expired/overflowing TTL, and an altered answer containing a different public or private address. Newly discovered numeric IP cannot alter pre-existing independently pinned allowlist. Discovery selection itself cannot transmit. A backward-clock selection gap was identified during review and fixed by the discovery author before this verification.
- Cross-package compile test explicitly fails privacy checks for forged endpoint plan, allowlist, and discovery roster. The staged package capabilities are empty.

## Reproduce

From this folder, given the exact pinned public reference source tree and installed Blood 0.0.22 and protoc:

```sh
BLOOD=/path/to/blood ./test.sh /path/to/pinned/rusty-kaspa /path/to/protoc
```

The test script verifies the exact source pins, stages the existing policy and discovery modules with their no-network package metadata in a fresh temporary workspace, regenerates/checks the fixture source, executes check/lint, VM and release-native tests, then demands 3 privacy refusals from intentionally invalid external-namespace struct constructions. Temporary workspace is removed. No externally sourced mutable DNS data is consumed by this regression. Recreating the fixtures is explicit: `python3 generate.py /path/to/upstream --protoc /path/to/protoc --write`; normal reproducibility checks do not mutate them.

## Actual verification

Blood 0.0.22: 12/12 VM tests, 12/12 native release tests; check passes, zero lint findings, 3 compiler privacy refusals expected. See `verification.log`, `fixture-receipt.json`, `SHA256SUMS`. The public discovery and proof-policy implementation, independently pinned in `test.sh`, remain sibling modules, not duplicated here.

No public DNS, connection, proof transfer or current TN10 history accepted. Next required milestones: isolate actual numeric-only dial and verified TN10 handshake behind explicit opt-in; enforce entire elapsed time and wire-byte limits including handshake/proof, disable automatic reconnect/redirect/peer discovery and arbitrary RPC, retain candidate/generation authority checks across transfer, and independently validate any proof/snapshot before state import. Real public connection requires separate approval and a safely provisioned environment.
