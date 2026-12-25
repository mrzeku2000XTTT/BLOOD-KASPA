# Actual configured genesis/current checkpoint import readiness in unified node

New source-only integrated **read-only** readiness command and actual
same-running-lifecycle check before local genesis service binds. It
composes the independently verified `tn10-current-checkpoint-import-gate`
(storage local genesis review and real current-import blocker) and
`pruning-trusted-history-gate` (separate configured genesis structural
history check and exact current declared-pruning proof diagnostic).
Prior verified running node, all previous gate and storage algorithms,
and fingerprints unchanged.

```
blood-state-ready --offline-acquire PREFIX ROSTER ROSTER_SHA \
  state-readiness LOOKAHEAD_PIN
```

At actual local configured genesis, positive immutable proof of local
empty state, existing known genesis, exact full-window proof and
separate genesis/pruning threshold. It is review only, no new state
activation. For recovered current state, actual sealed startup View,
source-replayed generation/catalog/checkpoint and precise declared
pruning/accepted-past/sequence commitments bound. The independently
verified pruning history gate receives the actual current declared
pruning point and exact captured header source. No phantom proof-level
lists, trusted consensus/root or alternate point supplied. Actual absent
point returns MissingPoint; current full-window authority refuses
MissingCurrentPredecessorAuthority; actual current persistence-plan
issuer refuses UnadoptedPruning. Local empty state cannot satisfy the
actual current accepted-past root commitment. Current accepted past,
predecessor/activation/window/pruning authority and current active state
write/import remain false.

Same `run-witness-service` actual single open epoch invokes this
readiness gate on exact current g7 after independent expansion and
before binding existing two local genesis read-only listeners. Current
negative readiness is expected and is not confused with a refusal of the
configured local genesis service.

Reproduce with `./test.sh`, pinned Blood/native Clang and optional
`PRODUCER_BIN`, `CAPTURE24_WORKSPACE`, `CAPTURE32_WORKSPACE` from prior
exact already verified runtime artifacts to avoid duplicate builds.
The script checks native local positive/current negative and exact
stable storage/pruning pins, native read-only actual 24/32, local
corruption refusal; then same running epoch/PID witness intake, exact
current readiness, actual local P2P/RPC, and explicit recovery. Test
artifacts copied into isolated private scratch, not mutated in place.
