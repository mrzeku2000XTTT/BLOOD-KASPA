# BK-GROK-005 — independent PR8 review

Exact head `c458c8bbe5c0bbd25649c23741b0334f98a64d28`; base `eec5299815ebf104e9bf63e80435360800be4a86`. All 12 files fetched from exact PR head; source ledger verified. Python digest assertions and prior header-parser source staged unchanged. Fresh Blood 0.0.22 VM 18/18, native 18/18, check/lint zero. No live peers.

Scope: KPEV1 input field presence, canonical preimage hash and declared direct-parent count; the proof is a shape witness, SMT/authority equality is not authentication, and the method never opens the existing predecessor authority store or issues a permit. A parent count is not authenticated linkage. The actual partial point and parent are refused. Useful diagnostic, but overlaps existing fail-closed readiness and does not add genuine pruning validation or synchronization. Do not merge it wholesale or count it as a full consensus port. Next BK-GROK-006 implements actual native GetBlock full-header serialization and an isolated reference-compatible RPC round trip; 007 handles GetBlocks pagination or adjacent missing handler.

[PR8](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/pull/8) · [New assignment](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/pull/8#issuecomment-8085143634).
