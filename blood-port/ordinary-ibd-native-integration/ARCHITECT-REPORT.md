# ARCHITECT:REPORT — BK-IVY-RECONCILE-001

**READY_FOR_REVIEW.** This is the sanitized source follow-up to [the prior local handoff](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/pull/19#issuecomment-8109316294), not a merge of PR #19 or a new synchronization claim.

Publication base: `e92799b88f240d2413a6d310ac3ae37d7d09b0a5`; ARCHITECT blob: `119a3bf0a2703fb204e1c176dbcea4b0c71bb084`. Original upstream Rust reference: `2607c4629fe3eddad4e957247c6955358fc96e04`. Open PR #19 receiver source: `cd7a85cc388c8bc97fdc77b3132e6155faadd8c9`. The review comment on this PR pins its exact head; the source manifest cannot contain the commit that contains it.

The current canonical stager, frozen 402-entry input manifest, ordinary observation, session, wire parser and fixture serializer were checked against GitHub at this base. From the prior handoff base, eight commits change 99 paths: 95 additions plus four edits (root README, ARCHITECT and two CLI corpus-fetch files). The canonical input fingerprints and 404-file patched source ledger were independently recomputed locally and matched. This additive package contains no current-main source deletions or edits.

### Published files

The 18-file package comprises `archived_entry.blood`, `archived_review.blood`, `canonical-runtime.patch`, `stage.py`, `fixture.py`, `fixture-roster.json`, `verify_binary.py`, `binary-receipt.json`, `check.log`, `native-genesis.log`, `vm-genesis.log`, `stage-identity.log`, `fixture-identity.log`, `handoff-identity.json`, `GITHUB-SOURCE-IDENTITY.json`, `README.md`, this report, and `SOURCE-SHA256.txt`. The latter fingerprints the other 17 files. The fixture roster lists public upstream file fingerprints and integer row selections, not raw archived frames. No generated binary, raw archive, private path or socket endpoint is included.

### Test evidence (actual Blood native, not mere wrapper staging)

Full existing native node `kaspa.tn10_native_node.main` was compiled
with Blood 0.0.22. Binary SHA-256
`15bbbd15a9612f674f506e3d99ca59749bded31a30f48b9390aac402599193ca`.
Combined check passed. One existing configured-genesis shape test passed
in each VM and native engine. Receipt `binary-receipt.json` documents
10 independent native process calls:

| Test | Result |
|---|---|
| Protocol 10, exact reconstructed archival fixture | Pass |
| Protocol 11, exact reconstructed archival fixture | Pass |
| Tampered archive | Refuse, exit 2 |
| Truncated archive | Refuse, exit 2 |
| Oversized archive | Refuse, exit 2 |
| Symlink input | Refuse, exit 2 |
| Unsupported protocol | Refuse, exit 2 |
| Unexpected argument | Refuse, exit 2 |
| Missing argument | Refuse, exit 2 |
| Absent file | Refuse, exit 2 |

Both positive native runs validate 1,025 + 173 headers; compare all 1,198
original ordered ID/Merkle root pairs against
`739b7f8ee594a2b799e6d772cec67ff70b4edefc1710c9b9ce7619e714501eff`;
send no new wire, compare exact two ACKs, and stop at structural HeaderGate
after Done. Both generic and actual Antipast Session refuse the 1,025
message. Missing ACK, premature Done, missing validation permission,
body-fetch and known-genesis completion refuse; no authenticated chain or
state is promoted. Existing parent, byte and 4,096 session caps unchanged.
Every private test input remained byte/link-identical after every process.

The release handoff stage regenerates all 404 file bytes of the exact
previously tested native source object set (ledger SHA-256
`6642ffcb92d651faf6873da61e9e95844273fc5ce96b6daf98933cb78e515928`).
The 4,911,881-byte historical input was regenerated and compared byte for
byte against the actual tested input: SHA-256
`ba73e52d213731c1989be9a342622b4dc27d69bc9f3b82fa9a905a1a5c6fa0cd`.
For this review the canonical stage and fixture regeneration were repeated, the exact previously compiled binary was rerun on all 10 cases, the combined typecheck plus the VM and native configured-genesis test each passed again, and the process receipt was byte-identical (SHA-256 `54cc45f7efdba2b8c33c4307be5c3f46ea1b31844ff29b6465f43d698ffcb6e1`).

### Limits / blocker

This is canonical native structural receiver integration through the actual
native executable, but only in a development-only, exact archival review command.
The original Rust-derived archive is skip-PoW; locator status and ordinary
permission in review are controlled callbacks. The real original native
local-reference collector stays restricted to the known configured-genesis
empty no-op and its opaque authority checks. No actual nonempty current
transport loop or independently authenticated current-history import exists.
No genuine socket exchange was rerun in this pass. No public peers, real
funds, state write, synchronization, production readiness, score increase or merge.
