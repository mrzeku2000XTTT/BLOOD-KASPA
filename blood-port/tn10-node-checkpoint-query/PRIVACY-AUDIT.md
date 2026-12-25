# Cross-package issuer boundary audit

Blood 0.0.22 treats unqualified bare `fn` as reachable by another
package using the fully qualified function name. Production internal
helpers now use explicit `priv fn`; this is a pure visibility change,
not a protocol, cryptographic, persisted-state or authorization policy
change. `privacy-source-manifest.json` records each affected source
file and exact before/after SHA-256 plus named helpers.

## Concrete privilege-boundary findings

- `kaspa.node_coordinator.wrap`: externally reachable bypass of the
  public `review_bound`/history provenance checks, could construct an
  opaque offline Review from an existing validated plan with arbitrary
  BlockReceipt/mode. Now private.
- `kaspa.node_replay_service.make_status`: could construct an opaque
  offline Status from a separately provided snapshot, marker and
  witness without the public `inspect_snapshot` verification of the
  witness/root/claim. Now private. `finish` and `authorize` internal
  validation/issuer helpers likewise private.
- `kaspa.node_state_plan.build_review`: direct lower assembly of
  opaque offline Review from an already validated persistence Plan
  but without the public exact intent/explicit external Policy gate.
  Now private. `trusted` internally fills explicitly scoped offline
  claim bits; these caller-assertion types are already public by
  declared offline design, but the internal convenience function
  must not be mistaken for a public issuer. Now private.
- `kaspa.replay_persistence.derive_meta` and
  `kaspa.header_pipeline.prepare`: exposed internal assembly steps;
  can produce intermediate derived metadata/graph contexts outside
  the intended caller path. Neither alone constitutes a public
  current consensus authority. Now private.
- Other listed production helpers, including current pipeline,
  coordinator, query, CLI and archive proof/sequence utilities, have
  been explicitly hidden for defense in depth. The public actual
  verification/query methods and public arithmetic interfaces remain
  unchanged. No newly granted current acceptance path.

## Actual compiler proof

A separate external package was staged against the previously verified
pre-hardening actual source graph. Seven exact qualified calls
(`wrap`, `build_review`, `trusted`, `make_status`, `authorize`,
`derive_meta`, `prepare`) compiled in Blood (checker exit0).
The *same* external package against hardened source got seven
individual `unbound_name` rejections (checker exit1). Removing the
negative probe restored checker PASS. No call was executed.
`issuer-probe.blood.external-negative` is included only as a test
fixture (not a compiled library). Run `privacy-check.sh` on the
hardened source and pinned compiler to reproduce all seven rejections
and valid workspace check.

All earlier observations remain scoped to offline laboratory or bounded
public archival evidence. A current authenticated predecessor,
accepted-past state, and full admission gate is still missing.

## Hardened native regression coverage

- Original offline node-replay-coordinator combined source workspace:
  checker PASS, VM5/5, native release8/8, lint0. Exercises the changed
  node plan/service/persistence/chain/driver/orchestrator and bounded
  header/context/queue/admission dependencies on their existing
  laboratory inputs; no current authority claimed.
- Older native offline node-state CLI: checker/lint0, VM3/3, native
  dev3/3 and release3/3, 34 independent native CLI subprocess
  verifications.
- Hardened actual historical mass sequence boundary: checker PASS,
  VM1/1, native release2/2 (full original Custom450 up to645 actual
  sequence boundary, with original signed/root-bound source641/644/645).
  Nested archive ordinary boundary, extended/later and active sequence
  state called via their existing public entrypoints.
- Hardened archive-history bridge: VM2/2, native release3/3,
  combined checker; full original320 and actual state/root/diff query.
- Hardened current read-only query: checker/lint0, VM1/1,
  native release2/2 and 14 independently checked subprocess
  commands; actual current and persisted replay observations remain
  blocked. Total 38 persisted evidence files unchanged.
- Actual final relay source receipt (dependency visibility change
  already independently verified) SHA256
  `51da5c1579dea1d4f18904518c036a85eeeda702aafc5fe462684d0b17d834bd`.
  Refreshed only `relay_receipt_sha256` in coordinator fixture manifest
  and subsequently only `coordinator_manifest_sha256` in query
  fixture manifest. Every actual original header/body/need/receipt
  value, all signature/economic/route/pin expected values and
  generator --check unchanged. New manifest SHA256s:
  coordinator `bef5211f890897575e43967b1c2240a17e2919c939db975cf6bab0118c9eee23`,
  query `5004117c4661116b0df5c3be5ec6ee6c90eef11db619fdb15bdbdef356b57cf4`.

Final current node-evidence coordinator rerun after the independently
verified receipt fingerprint updates: check PASS, lint0, VM1/1,
native dev3/3 and release3/3. All original observed-signature and
exact durable-catalog rebind tests retained closed admission gates.
