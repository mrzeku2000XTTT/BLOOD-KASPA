# Testnet 10: one native proof-request and terminal progression

This overlay combines the reviewed native node, sealed current-readiness gate, no-shared locator/request review, candidate review, and terminal proof replay into one actual compiled Blood node entry point:

```text
node --offline-acquire PREFIX ROSTER SHA proof-progression LOOKAHEAD_PIN LOCATOR SHA [FRAME_BUNDLE SHA]
```

All paths / digests are explicit bounded local files. Start with an existing clean, verified acquisition generation, e.g. the reproducible archived 24-row capture. The no-shared locator in this regression is a locally encoded protocol fixture composed from the exact acquired current target and its declared pruning hash. It is **not** an observed current peer response.

The composed operation opens only one native startup View. The no-shared planner uses the sealed local genesis authority, exact persisted target header, its computed hash and no-skip fixed PoW result, and the pinned v2.3.0 no-shared branch thresholds. The terminal operation checks the same generation, source, target, and declared pruning point, and cannot import current state. Existing locator, request, terminal, candidate and readiness commands are still available.

Without a proof bundle it returns the exact next v11 KaspadMessage request, official protobuf field 48 (`820300`), without transmitting it. It does not authenticate a remote cumulative-work claim or pruning point. With a proof bundle, the original proof-wire state machine must consume all levels, route, unique header/preimage bindings and terminal response. A complete opaque wire-review result is not a consensus-adopted proof.

The available complete official historical proof transcript consists of 251 level chunks plus terminal, for configured genesis. It is correctly rejected as today's pruning proof. It has an independently recorded historical route, not a response correlated to the new offline request. Fields such as `remoteProofAuthenticated` and `wireResponseCorrelatedToLiveRequest` remain false. This is why the command reports `ArchiveProofReviewedBlocked` and gives no next trusted-data, SMT, UTXO, or state-import authorization.

The join therefore exercises a meaningful native progression: current header/body acquisition -> deliberate no-shared proof request -> complete archived proof wire review -> same persisted current candidate's authority gate. No request is sent, and no header or UTXO is promoted. A future authenticated current historical proof, not merely another self-asserted hash pin, is necessary to proceed.

## Reproduce

Use the existing pinned upstream hydration instructions and Blood 0.0.22:

```sh
HYDRATED_SOURCE=/path/to/hydrated/source \
CAPTURE24_WORKSPACE=/path/to/verified/archival/capture24 \
bash blood-port/next-tn10-proof-cli-integration/test.sh
```

If CAPTURE24_WORKSPACE is omitted, the verified upstream capture harness builds the disposable archived generation using the same native executable. The source stage verifies exact prior source SHA-256 pins and mechanically factors the existing request-planning body around a typed receipt; it does not rewrite the underlying request predicate. The verification code independently derives current target/header/hash/declared pruning identity from the pinned roster, generates the official request using protoc, replays the original public genesis-proof captures, compares the combined operation to the existing dedicated commands, and compares every state file before and after each read/refusal.

No public peers, keys, signer, transaction submission, mainnet, faucet, or mining operations are needed. Public sync and independently accepted current history remain unproven.
