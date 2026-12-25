# Unified native node: actual isolated genesis proof readiness

This is an additive source-only integration of the previously verified `tn10-unified-state-readiness` executable, the exact `peer-pruning-wire-sync` native transport, and the typed `genesis-wire-pruning-authority` verifier. It is **not** a production/current Kaspa full node, state adoption, current IBD catchup, or public network client. It uses only literal loopback in an explicitly isolated experiment. No signing, mining, discovery, external peers, funds, or current state writes.

The prior official-reference native client already enforces Version/Verack/Ready and exact matching Pong; ordinary locator and RequestHeaders reaches its separate external HeaderGate; v11 actual proof streams 251 levels and ends; empty UTXO streams data/end and exact root; wrong-point UTXO/SMT refuses. This overlay preserves all those native methods and modifies staged copies only to return the actual raw frames *received through the socket* into memory. Four fresh connections to the same checksum-pinned official Rust process obtain the normal 258 application frames and actual negative probes (trusted-pruning partial points + Reject, SMT Reject, and v10 proof Reject). The original proof response capture is **not** compiled into the new consumer or used as runtime input. The expected independent transcript digest is fixed, and the opaque authority rechecks exact canonical genesis header/MLS comparison, actual compiled proof shape/empty MuHash, strict negative payload text, and the locally independently verified genesis body layout. Missing transport or missing/mismatched frame refuses.

The unified front binds the actual live proof to the genuine persisted local checkpoint/readiness before and after the network operation. The only eligible scope is configured TN10 genesis `f896a303…c4370`, known local empty root `544eb314…cac0` with proof seal `f9d5a8fc…402e`; a captured ordinary candidate's target and declared pruning point cannot obtain a local state token from this root. The actual current prestate/history/persistence gates remain unchanged and closed, including `MissingCurrentPredecessorAuthority`, `MissingPoint`, and `UnadoptedPruning`. The positive genesis root is not activation or adoption, not evidence of a non-genesis SMT/trusted sub-DAG, not permission to write/accept ordinary state. The ordinary header branch still ends at its external HeaderGate; the complete real current IBD path requires genuinely authenticated ancestry, DAA/median windows, non-genesis pruning authority, trusted body/anticone status, accepted-past state and sequence/UTXO commitments.

## Native commands

With the existing verified private runtime source roster and independent pins, on an isolated network/PID namespace containing only the official fresh configured TN10 reference:

```sh
blood-tn10 --offline-acquire PREFIX ROSTER ROSTER_SHA proof-readiness LOOKAHEAD_PIN REFERENCE_PORT --isolated-loopback-reference
blood-tn10 --offline-acquire PREFIX ROSTER ROSTER_SHA serve-proof LOOKAHEAD_PIN REFERENCE_PORT --isolated-loopback-reference
```

`proof-readiness` performs read-only review. It emits actual reference frame markers, prior native state-readiness JSON, and a joined live-genesis-proof-readiness JSON with exact independent proof and current gate pins; no file writes. The second command is the same native entrypoint, starts the actual local lifecycle, obtains the same live evidence, then binds the existing authenticated genesis-only read-only P2P/RPC service within the same process/epoch. Unavailable/reference-invalid response never supplies a positive live marker. It changes only the normal lifecycle marker, not current-state bytes. Existing `--offline-acquire` dynamic source and witness commands remain available.

## Reproduce independently

Use previously checksum-verified Blood 0.0.22 and compatible Clang/LLVM19, protoc, Python3 and dedicated private scratch TMPDIR. The official v2.3.0 reference release ZIP must be locally available, independently verified by exact archive/executable hashes. No dependency downloads or public peer access. The test runs in fresh Linux network and PID namespaces with only `lo`, no external route, explicit fresh HOME/data, and literal loopback reference listener. Use the exact prior runtime current24 store if retained (copied before review); otherwise the tests reproduce that prior actual dynamic fixture from verified source.

```sh
REFERENCE_ZIP=/verified/rusty-kaspa-v2.3.0-linux-amd64.zip ./test.sh
# optional:
# CAPTURE24_WORKSPACE=/private/prior-verified-capture24
# OUTPUT_BIN=/private/tn10-native
# OUTPUT_RECEIPT=/private/live-receipt.json
```

Source provenance: prior native source/stage ledgers, pinned official raw wire receipts, exact transport source/codec dependencies and the independently verified authority receipt are checked. Only deterministic staged transport retention and native entry changes are introduced; no prior package file is edited. All substantial 251 observed proof chunk frames are checked absent from the native consumer executable. External compiler probes refuse the lower private join/display helpers. No raw reference payload fixture in this package.
