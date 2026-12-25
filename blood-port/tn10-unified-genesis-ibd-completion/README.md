# Unified native ordinary IBD: genuine known-genesis no-op completion

This is an additive source-only continuation of `tn10-unified-live-genesis-proof`. It preserves the exact actual ordinary IBD `Session` obtained from a fresh configured TN10 official Rust reference's live h2c locator and RequestHeaders exchanges, rather than discarding it at the external HeaderGate. All four genuine live proof/UTXO and denial exchanges are retained exactly as previously verified, and the original response bytes are not embedded in the new runtime.

The **only positive completion scope** is the already-known configured reference genesis. The actual remote locator has exactly one entry, its sink, pruning point, known shared block, and relay identity all equal the configured genesis. The actual DoneHeaders contains zero descendants/chunks. The previously authenticated persisted local genesis header/body and empty UTXO already exist; there is no missing body to request and no new state to write. This is a legitimate zero-descendant/zero-body ordinary exchange, not a historical nonempty synchronization or a current-synced flag.

## Actual state transitions and authority

`kaspa.reference.collect_genesis_observation(port)` performs the actual four native loopback exchanges and returns an opaque `GenesisObservation` containing the genuine retained `kaspa.ibd.Session` and exact actual raw proof/UTXO/negative frames. No caller-supplied Session or success flag can construct it. `observed_capture` is read-only; `genesis_wire_pruning.verify_capture` performs independent strict verification as before, including configured genesis header/MLS proof and empty UTXO root. The native entry freshly reopens its exact persisted local startup View, requires the lifecycle digest unchanged from its independently verified state readiness, and passes actual `LocalAuthority` together with opaque `GenesisObservation` and opaque wire Root.

`complete_known_genesis(observation,wire_root,local_authority,monotone_clock)` checks exact raw capture digest, genesis proof pin, root, known local genesis body status, zero descendant header/body state, and exact actual local/remote sink/pruning/relay identity. It operates on the retained actual ordinary session through the original native methods, checking each real phase:

1. `HeaderGate` to `ConsensusGate`, via `after_headers`.
2. `ConsensusGate` to `BodyReady`, via `allow_body_fetch`.
3. `BodyReady` to `CompleteEvidence`, via `finish`, because the independent authenticated local body is already known and the actual ordinary session has no missing candidates.

The prior low-level IBD interface takes explicit booleans; these are now derived only after the exact opaque authority and actual session checks, never supplied by the public API caller. External callers cannot forge a live observation, forge a completion, or call the private session-shape gate. The completion report contains actual transition vector, zero new header/chunk/body batch/response counts, known local body, reference-complete status, exact typed digest `KBIIBD01`. The native front separately continues to refuse ordinary current candidate admission, prestate, state write, pruning import, SMT/trusted history and synchronization. All these false statuses are retained even when the already-known reference-genesis ordinary no-op reaches its terminal evidence state.

## Reproduce

Same unified native commands, actual exact isolated reference and prior private checked current24 roster as previous module:

```sh
REFERENCE_ZIP=/verified/rusty-kaspa-v2.3.0-linux-amd64.zip ./test.sh
# CAPTURE24_WORKSPACE may optionally point to prior independently checked store.
```

The new harness reuses the prior exact source-checked actual protobuf/official Rust/native local lifecycle harness, adding an independently recomputed known-genesis ordinary completion digest and exact zero new header/body counters. The runtime records no ordinary current synchronization or accepted-state writes. No prior source package or public-network action is changed.
