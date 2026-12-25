# Blood-native wallet read-only SDK/CLI context

Pinned Rusty Kaspa v2.3.0 and Blood 0.0.22. **Watch-only public fixture
review, not a wallet with keys, hardware signing, storage or network
operations.** SDK wallet-display maturity is not the same as consensus
coinbase maturity.

## Ported

* Exact pinned wallet SDK default maturity/stasis settings for Mainnet,
  Testnet10, Testnet12, Simnet and Devnet. Threshold comparisons equivalent
  to the SDK at equality boundaries, using overflow-safe age arithmetic.
  Explicit, reviewed threshold override requires coinbase maturity greater
  than fixed stasis and user maturity >0. No hidden global settings.
* Script ↔ network-prefixed address for the three exact upstream standard
  script classes (Schnorr public key, ECDSA public key, script hash) with
  strict script version/shape/checksum and address prefix. This translates
  public payloads already encoded in a script or address; it does not
  derive keys or prove ownership or spendability.
* Integer-only decimal amount parse; explicit Strict mode rejects excess
  precision, SdkTruncate mode reports truncation, no f64 conversion or
  unsigned-integer overflow. Canonical ASCII numeric input with optional
  leading plus/ASCII whitespace, decimal only, explicit error for malformed
  or nonnumeric characters. Exact grouping, eight trailing decimal places
  or trimmed output, CLI KAS/TKAS/SKAS/DKAS suffix. These are stable
  exact-integer outputs rather than a bit-for-bit reimplementation of
  the Rust SDK's floating-point display at extreme values. SDK-compatible
  truncation is intentionally still stricter than unchecked Rust
  multiplication/parser corner cases.
* SDK UtxoContext-style snapshot balance: mature and pending sums and
  all three UTXO counts, with stasis amounts excluded from balance but
  available separately as diagnostic, no outgoing activity. Exact
  watch script matching against the opaque verified complete archive
  UTXO state at its exact authenticated historical root/DAA. No caller
  can forge Snapshot from arbitrary rows; watch addresses are explicit,
  duplicate watches refused. Only normalized historical Devnet fixture
  snapshot scope is supported, including custom wallet display
  thresholds, never current Mainnet/TN10 authenticated balances.
* Pure caller-supplied display-only SDK outgoing-balance projection:
  accepted records excluded, compound and batch amounts included in
  aggregate expense, final payment amounts separately exposed as outgoing,
  consumed mature values included and subtract saturates at zero.
  `deficit` reports the upstream consumed<outgoing consistency warning.
  This does not create outgoing transactions or modify any UTXO or
  validate local pending wallet ownership. It never confers live balance
  authority.
* Plain-text SDK BalanceStrings equivalent, with pending shown only if
  nonzero, N/A when unknown, exact integer currency format. No ANSI
  colors, locale/padding, global CLI session or online RPC.

## Evidence

Twenty checked-in original official SDK address fixtures from the
existing source tree (all four prefixes, three standard script classes);
independent Python checksum/script oracle and exact round trips.
Pinned maturity/equality/overflow cases, malformed amount/strict
precision cases, outgoing accepted/compound/batch/final arithmetic and
saturating deficit, exact integer display and unsupported scripts.

Native complete public Custom450 source688 accepted-past state
(1,158 immutable genuine historical records at original root
499d9e1403bf7c5bd2c0a845283772543a64e501276735dbe374b4960ee7032c,
DAA686), watch address derived from the archive's **public** repeated
P2PK script. Independent Python classification verifies:
- SDK Devnet defaults: 1,040 mature UTXOs totaling 25,387,999,999,791 sompi;
  68 pending totaling 2,464,000,000,135; 50 stasis totaling
  2,200,000,000,070 (diagnostic only).
- Explicit wallet display maturity 201 coinbase,5 user:
  938 mature totaling 20,855,999,999,653; 170 pending totaling
  6,996,000,000,273; same 50 stasis.
- Separate absent public synthetic watch shows zero, duplicate watch and
  cross-network attempt refused. No live balance/ownership/spendability
  implied.

VM25/25, native26/26, lint/check clean, three external privacy probes
compile-refused; see verification logs. Genuine source corpus and public
SDK fixture addresses only, no personal transfer fixture.

## Reproduce

Fresh source-only clone prerequisite from repository root:
`python3 blood-port/cli-replay/fetch_public_corpus.py` restores allowlisted
pinned public upstream reference files. The local isolated source runner
materializes relevant prior compressed fixtures. `python3 materialize.py`
verifies/restores our two generated source artifacts using only
deterministic compressed ASCII checkpoints, exact SHA-256 and absent-only
atomic link. `./test.sh --native` runs source regeneration checks, check,
lint, VM/native (pinned Blood 0.0.22 and LLVM/Clang19).
`./test.sh --probe-visibility` exercises three compile-only privacy
rejections; no forged caller program runs. See source receipt for pinned
Rust references and independent fixture totals.
