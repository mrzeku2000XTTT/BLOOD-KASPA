# Grok PR 6 — independent BK-GROK-003 review

PR https://github.com/mrzeku2000XTTT/BLOOD-KASPA/pull/6 exact head 677682421e59d4c6f4c436c70e44e9a65c5aa3ef. Agent report BLOCKED; remains open and unmerged.

- All 12 exact Git file blobs verified, 11 source SHA-256 entries match. Four existing core header-parser files staged unchanged from exact PR head. Independent Python verifies all four fixture documents and digest locks.
- Native Blood 0.0.22 check/lint clean; VM 19/19 and native release 19/19 independently reproduced.
- Genuine full 61-level controls recompute 395c91a2… and 8fd74661…. The exact point and first parent one-level REST projection still fail canonical IDs c40a62c0… and e6e444b9…; no invented parents. This is a genuine input-driven diagnostic over KHPV1 supplied header text using existing Blood hash core, not fixed Boolean results.
- Three public kaspa-ng/kaspa-rest-server original source files checked; all three exact Git blob IDs match PR SEARCH.json. The DB fallback maps one-level direct parents; block-list RPC uses lowHash forward query. Virtual-chain/selected-chain endpoints cannot produce the absent historic higher-level vector merely from these fields. No public peer requests or current authority.

## Hardening before runtime integration

The parser checks declared level count ≤512 and final actual count, but parse_level scans all comma-delimited supplied hashes and performs per-level duplicate checks before enforcing seen == declared count. A malformed large roster can consume unnecessary work inside the 524,288-byte overall input cap; enforce seen < declared count **before** each hash parse and global 4096 bound incrementally. field_starts similarly collects every separator before checking expected roster size; cap it at the maximum valid 269 fields at scan time. These are input-resource hardening recommendations based on source inspection, not a claimed exploited production bug. Also use portable BLOOD_EXE/PATH rather than a machine-specific Windows default.

Useful edge verifier, do not treat it as a general JSON/RPC projection importer or consensus authority. BK-GROK-004 now active: exact full RPC mapping plus bounds hardening, then BK-GROK-005 readiness composition. Current target/parent, SMT/processing predecessor and proof are still absent. No merge.
