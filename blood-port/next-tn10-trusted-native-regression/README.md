# TN10 actual native trusted transport independent regression

North Star: independent Blood Kaspa implementation with full equivalent Rusty Kaspa behavior. This lab is a deliberately narrow IBD transport integration test: same native parser reads structural trusted history after a bounded pruning proof, remaining entirely untrusted. It is **not** validated trusted state, current non-genesis proof authentication, finality, snapshot import, synchronization, wallet or mainnet readiness. No public peer contact, funds, signing, mining, keys, transactions, or remote changes.

## Independent wire observation

The harness only runs under a fresh isolated user/network/PID namespace with only loopback and no external route. A bounded TCP relay connects two literal 127.0.0.1 ports and forwards bytes unchanged, observing actual HTTP/2 DATA frames and gRPC record boundaries. It independently parses top-level protobuf oneof and request/response IDs rather than believing a parser's receipt. The exact canonical requests are regenerated from the pinned official v2.3.0 messages.proto using protoc:
 
- field48 proof request, request ID71, no response ID/payload: `820300b00647`
- field40 pruning-point/anticone trusted request, request ID73: `c20200b00649`
- field56 continuation, both IDs blank: `c20300`
 
Before the new builds, this observer calibrated successfully against the prior actual native loopback fixture: **252/252** incoming proof chunks/terminal matched the archived official wire SHA-256, and the one outgoing application request matched exact field48. All other traffic was restricted to the required Version/Verack/Ready/Ping/Pong handshake. See `WIRETAP-CALIBRATION.json`.

## Actual diagnostic and structural fixture

The new shared native transport is tested against a genuine SHA-pinned separately launched official Rusty Kaspa v2.3.0 daemon on an isolated fresh configured-genesis data directory, outpeers=0, no DNS seeds or UPnP. On the same native stream the proof request receives the exact configured-genesis proof, field40 receives real field47 history followed by blank Reject22, matching archived official bytes. This is an exact reference **refusal** of further trusted history, not a successful current sync.

The separately identified native fixture has a synthetic non-genesis point and synthetic singleton proof. Positive capture must observe exact field47/history, 2 metadata chunks (3 DAA rows), metadata Done, one full entry and 98 distinct tail entries; only then exactly one blank field56; then final 100th entry and Done. All 252 synthetic proof records and 105 trusted records are compared to the independently generated protoc fixture manifest. Exact wire chronology is asserted, and the synthetic observation explicitly cannot grant current admission. Negative modes cover partial/incomplete proof, wrong route or point, wrong trusted order, wrong route/point, early Done, invalid Merkle root, duplicate metadata, disconnect, timeout, oversized record declaration, and no terminal after the required continuation. No claim is made that a client can prove a remote peer's pre-send chronology from local wire buffers alone; the positive fixture waits for the actually observed credit. The separate aggregate capture budgets remain conservative local bounds, not network protocol limits.

The optional actual combined runtime uses immutable persisted candidate source, separate sealed genesis history diagnosis and existing terminal/snapshot gates, proving no current state authority or follow-on request. Original archived and disposable candidate stores are checked byte-for-byte, including no unexpected new files; no fixture code is used by the official reference. 

## Reproduction

Use exact shared already-compiled native test binary, pinned official reference executable, hydrated pinned source tree, and optional integrated native node and old/latest verified stores:

```sh
outer="$(readlink /proc/self/ns/net)"
PYTHONDONTWRITEBYTECODE=1 unshare --user --map-root-user --net --pid --fork --kill-child=KILL \
  python3 verify.py /path/to/trusted-binary /path/to/pinned-kaspad /path/to/source \
    /scratch/new-work /scratch/receipt.json --outer "$outer" --protoc /path/to/protoc \
    --integrated /path/to/shared-native-node --old /path/to/older --latest /path/to/latest
```

No duplicate heavy native compilation is required. Native standalone and integrated QA are complete only when the measured verification receipt records them; fixture/calibration evidence does not itself advance the 16/100 full parity register.

## Measured standalone native results

**15/15 actual cases passed** on shared native binary SHA-256 `6f0f0cce9dd8b3ebc5e313600962511c0a41a549a573d5b3a580616805013e92`. Genuine v2.3.0 reference over real isolated loopback completed the 251-level singleton proof, received exact field47 history (SHA `c2453eb58704e09cfdeebe0a122d353197a50c9dd7ca98271ff7df909638d1d0`) and genuine blank Reject22 (SHA `efa0ffc7f4a363392bb32785cd100d906a3d46d6bba6d78ead611bd58f34d93e`). Independent observer initially refused to interpret compressed gRPC; the native peer had correctly negotiated gzip. The observer now safely decompresses gzip with an explicit 8 MiB inspection cap while forwarding the original wire unchanged; each compressed transport record and decompressed protobuf record has its own hash. This corrected the observer, not the native receiver. The official peer's ordinary empty RequestAddresses was paired with the exact empty Addresses reply only; no address advertisement or discovery occurred.

Synthetic fixture successfully produced 2 history rows, 3 metadata rows, 100 entries (1 full body and 99 distinct tail headers), one blank credit, 107 directed structural capture records and 23,713 protobuf bytes; explicitly `current_admission=false`. The independent actual TCP observer matched all 252 synthetic proof records, all 105 trusted inbound records, and exact request/credit chronology. All other 13 native fixture modes refused, with specific expected error labels and no extra application requests: proof incomplete/wrong route/wrong point; trusted wrong route, early Done, disconnect, timeout, wrong Merkle/root, wrong point, duplicate metadata, ordering, overcap, and no response after field56. The oversized gRPC declaration of 2,097,153 bytes was actually seen and refused Bounds. Partial after-credit and initial trusted timeout both returned Timeout around 3.0 seconds under the explicit 3-second local fixture budget. Every standalone client home remained free of files. See `VERIFICATION.json` (per-record hashes and all cases) and `verification.log`. This is local transport evidence, not a current authenticated proof/state or general parity-score completion.

## Measured actual integrated native result

The separately compiled production reference-only native CLI additionally passed **1/1** actual configured-genesis diagnostic (total **16 actual cases** across standalone and integrated receipts). The independent wire observer again matched all 252 official proof frames and both genuine history/refusal application frames byte-for-byte on one H2 stream, exact field48/id71 and field40/id73, and no field56 or subsequent snapshot/trusted/SMT/UTXO request. Six independently SHA-verified long synthetic reference/metadata/body/tail frames were absent as both exact raw bytes and hex text from the integrated executable. The native receipt presented only the blocked current candidate and sealed local genesis diagnostic: `trustedComplete=false`, `trustedStateAuthenticated=false`, `currentProofAuthenticated=false`, `snapshotRequestEligible=false`, all next requests/import/sync false, `currentBlocker=LocalGenesisCannotAdvance`, and post-transfer authority rechecked. The actual older 29 and later 70 original files plus 70 disposable current state copies remained byte-identical; no extra writes, and the exact roster and locator pins remained intact. See `INTEGRATED-VERIFICATION.json` and `integrated-verification.log`.

These results close a local trusted transport observation boundary and do not change the requirement for genuine current-public-peer proof authentication, consensus verification, and safe snapshot admission before claiming a synced independent Blood node.
