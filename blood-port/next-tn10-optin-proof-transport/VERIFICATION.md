# Verification (Blood 0.0.22, pinned Rusty Kaspa v2.3.0)

* Combined native acquisition checked and linted with zero findings.
* Exact source stage reproduced independently, after the snapshot overlay
  and narrow connection-IP factor. Combined source ledger:
  `f213ef835e877b8fe1170740fe4eacbc2c2fdfed7e5f597b1899fe0599c6735a`.
* Released native entry `kaspa.tn10_native_node.main` built in 143.10s,
  peak child RSS 1,278,256 KiB. Binary SHA-256:
  `0d0a72a8f47cd80e050d1e55b4117f25f4d1321538e86f8e1471eb9c9ce8ed2f`.
* Actual independent, checksum-pinned official reference at controlled
  11.4.5.6/32 **within a fresh lo-only no-external-route namespace**.
  Two separately launched official daemons each emitted genuine proof
  logs for exactly one v11 request. Complete 251-chunk configured
  genesis diagnostic returned exit 0 as a blocked, content-only review;
  exact current-pruning-point request returned exit 2/no receipt when the
  received genesis proof did not match. Original and copied 70 durable
  candidate files unchanged in every case. Reference and network
  isolation receipts: `verified-controlled-reference.json`.
* Original literal-localhost native proof command passed on this same
  binary with separately launched official reference in the old lo-only
  harness, including the new false-only proof-snapshot content gate;
  `verified-preserved-loopback.json`. No previous authority gate relaxed.

This is real native proof-only transport to a deliberately controlled
numeric endpoint and current-state refusal, not external/public contact,
accepted history, live IBD, full validation, independent synchronization,
or funds handling. Independent adversarial pre-socket and wire-cap tests
are reported separately by the regression package.
