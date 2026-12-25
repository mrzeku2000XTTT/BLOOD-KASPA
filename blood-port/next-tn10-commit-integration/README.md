# TN10 current candidate + atomic state-plan preparation refusal

A new storage-specific, **read-only** gate in the actual existing Blood native candidate-review command path. It binds an independently reopened local configured genesis and the real recovered TN10 candidate catalog generation to an exact separate laboratory state projection and WAL. No live plan can be issued by the current authority model. No actual node DB, current UTXO set, transaction admission or public peer is opened/changed.

## Exact boundary

`genesis_pair(view)` accepts the real opaque native startup View and independently verified configured Testnet 10 genesis state. It confirms the local genuine capture/proof and known empty genesis UTXO commitment against the existing Blood bootstrap and commitment implementation. For the existing `storage-revision-replay` metadata contract it materializes a **new deterministic offline projection**, not the native node's genesis-checkpoint format and not a serialized RocksDB VirtualState: selected index 0 ↔ actual genesis ID, highest index 0, no UTXO rows, opaque review marker `KB10COMMITREVIEW || genesis`. The actual pinned `utxo-persistence`, logical complete-witness comparison and WAL-header implementations generate its 190-byte image and 24-byte WAL. Independent Python construction yields:
- projection image SHA-256 `3b2169a0b13e81d7cfcce9b4cc27a8dc8c3f5c92dbcdd062f751de11fbd44192`;
- empty journal SHA-256 `08c894aa96b011aa5893bca5e0a221c2a08d1daca1ffdade9a11c7f23cdab9f1`.

`bind(view, ID, Pins, checkpoint_bytes, wal_bytes)` independently joins the actual sealed native startup and exact current recovered lifecycle, generation and catalog digests. It uses the real `startup.candidate` and original header bundle authority, checks the canonical hash and fixed declared-target proof, declared accepted-past UTXO and sequence roots, catalog row identity, and actual isolated body Merkle root where present. It preserves the observed selected-parent identity, if known, and checks that the only currently authenticated local status is the already-verified configured genesis. An observed selected-parent ID or body-only proof never establishes current predecessor authority.

The existing snapshot decoder and actual WAL replay must recover exactly the independently derived empty-genesis projection, revision 0, zero frames, no incomplete tail. A correctly checksummed but newer revision is refused, not treated as accepted state. The candidate source/UTXO/body/authority fields and all original write blockers are opaque bound evidence, not caller-supplied authorization.

`prepare_current(bound, optional_block_state_plan)` accepts only that bound view. An optional detached existing `blockstate.Plan` would have to match the exact recovered image and isolated body root, complete new canonical physical witness, selected predecessor/candidate index and reverse mappings, and individually rederived new MuHash root. It uses the actual previous journal classifier for before-clean state, not an optimistic write. Even those equalities only establish bounded content and ordering; they cannot grant the missing authenticated predecessor history, processing pruning, DAA/PMT, sequence lanes or contextual transaction authority. The function refuses missing body, selected parent, authenticated parent or ultimately current authority. CurrentPlan is private and **has no issuer or write API**. In particular, no caller boolean or external blockstate.TrustedContext declaration can promote a synthetic state plan to real current state.

`commit-prepare ID GEN CAT LIFE CP WAL` is added to the existing native acquisition CLI in the reviewed temporary stage. It accepts immutable generation/lifecycle pins and paths to the separate privately created lab projection image and WAL. It uses only bounded non-follow reads, invokes the current gate and returns an explicit refusal JSON with original write barriers and stateWritten/planIssued false. It never calls any state-write routine or emits a proposed active image. The command does **not** create or edit the supplied projection files.

## Reference source and fixtures

Pinned official v2.3.0, commit `2607c4629fe3eddad4e957247c6955358fc96e04`:
- [virtual_processor/utxo_validation.rs](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/virtual_processor/utxo_validation.rs), SHA-256 `dc018541a13ddf7f06eaae96d6f427eff57d3ab63302cfab3fc5bbbcd8bcd2a0`. The commitment is accepted **past** state derived from selected parent and ordered mergeset, not the candidate's own transaction body.
- [virtual_processor/processor.rs](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/virtual_processor/processor.rs), SHA-256 `dbee4f3fcb30c0ed9f4bc27db3c208f6233bf4493e8e7e51a4de7d069e22c5bb`. Its atomic WriteBatch couples UTXO changes, virtual state and selected-chain mapping. The previous local Blood journal is a laboratory logical mechanism, **not** RocksDB compatibility. No imitation of upstream current acceptance is claimed. This lane compares local exact snapshot/replay, original canonical capture identities and actual candidate authority; it does not execute a new compiled Rust consensus oracle.

The genuine immutable ordinary TN10 captured candidate is `7c5de0d41b43cad54969d76a1cca09430ea838dfb6a02251f570d5451cf7e577`; its exact header/body source and roster are independently regenerated by the existing native acquisition fixture producer. Confirmed configured genesis ID is `f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370`. The native capture includes unavailable authenticated predecessor history. The test-only detached block-state fixture is explicitly unrelated **synthetic** earlier proof and uses its existing numerical trusted declarations solely to prove that a valid local Plan can be rejected by this current gate. It is not historical Testnet 10 state. No valid non-genesis TN10 commitment plan is fabricated.

## Reproduction

Use verified Blood 0.0.22, the supported native clang/lld, Python 3 and the already hydrated pinned source/reference/fixture tree used by the previous native candidate stage:

```sh
HYDRATED_SOURCE=/path/to/pinned-hydrated-v2.3.0 ./test.sh
```

The new stage overlays only the new command and package dependency on the prior candidate-review stage. It retains the exact pre-existing source implementations and adds the prior block-state/accepted-state/revision/journal adapter packages with one existing canonical transaction codec package alias adapted. Exact source pins in SOURCE-SHA256.txt and prior staging receipts are enforced. The previous block-state synthetic fixture definitions and helpers are copied into a scratch-only test factory. The VM selection is the small pure gate/WAL tests; the full real block-state fixture additionally requires native execution (the VM's fixed 64 MiB allocation cap refused that heavy native-level proof). The native fixture driver checks each command against independent canonical capture bytes, confirms stale generation and altered-image/altered-WAL rejection, and hashes every private file before/after each attempted preparation. No public data fetch or service is initiated by the native executable.

## Remaining gate

Only a real, independently established current TN10 predecessor/history+pruning+UTXO/sequence authority can permit issuing and committing a new atomic plan. This work binds that future path and refuses all unsupported state today, keeping current candidates and active storage separate. It is not independent public sync, accepted ordinary state, or production storage readiness.
