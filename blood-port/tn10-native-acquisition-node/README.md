# Native TN10 acquisition executable (offline public evidence)

This extends the existing `tn10-native-node` startup, read-only query and
durable evidence store. Unlike its recorded-fixture convenience command, the
new native executable accepts *runtime* independently SHA-256-pinned
canonical header source rosters and actual raw routed body/header response
files. All bytes go through the Blood parsers, fixed-proof checks, exact route
matching, original block-body isolation, source-linked expansion, nonlinear
dependency driver and the same persistent generation/candidate catalogue.

It is **not a synced node**. Only the genuine configured TN10 genesis is
authenticated. Partial captured header proof is not predecessor body/status
authority. Actual current accepted-past UTXOs, full contextual history and
current pruning adoption remain unavailable. Historical route identifiers
are replay-only, never transport authorization; there is no Net capability.
The current node intentionally cannot write/admit a candidate into active
state or transmit any route. The predecessor-priority driver additionally
distinguishes exact missing direct, higher-level and non-genesis pruning
references and the next permitted offline evidence transition.

## Build and run (Blood 0.0.22)
The prior verified compiler/native toolchain is required. The source-only
runner assembles byte-identical dependencies, restores the checked compressed
transaction evidence fixture using the published materializer, performs
check/lint, VM and native tests and genuine native process checks.
`OUTPUT_BIN=/private/path/blood-tn10-acquire ./test.sh` writes the binary.
`python3 generate.py --check --emit /existing/private/fixture-dir` creates
the externally supplied files and a separate manifest of their exact SHA-256
digests from the original immutable public capture. The native binary embeds
only configured reference genesis capture/proof, not the source/response
recipe. The separate `fixture-manifest.json` is a reproducible oracle, not an
admission authority.

Define command prefix (replace variables with actual independent pins; never
automatically trust a downloaded file's self-reported hash):

```
blood-tn10-acquire --offline-acquire <private-prefix> <roster-file> <roster-sha256> init
blood-tn10-acquire --offline-acquire <private-prefix> <roster-file> <roster-sha256> seed <source-pin> <target-id> <batch> <route>
blood-tn10-acquire --offline-acquire <private-prefix> <roster-file> <roster-sha256> body <target-id> <canonical-body-file> <body-sha256>
blood-tn10-acquire --offline-acquire <private-prefix> <roster-file> <roster-sha256> receive <raw-routed-response-file> <wire-sha256>
blood-tn10-acquire --offline-acquire <private-prefix> <expanded-roster-file> <roster-sha256> expand <source-pin> <next-route>
blood-tn10-acquire --offline-acquire <private-prefix> <roster-file> <roster-sha256> retire <next-route>
blood-tn10-acquire --offline-acquire <private-prefix> <roster-file> <roster-sha256> status
blood-tn10-acquire --offline-acquire <private-prefix> <roster-file> <roster-sha256> recover --prior-process-stopped
```

A roster may grow/reorder as independently pinned source bundles become
available. It must preserve every original source set needed by the active
durable event transcript (not just the latest set); the source pin binds exact
row order. Each command requires a single writer and only the explicit local
private prefix. A mutation validates source and action and computes the
actual atomic plan *before* opening the startup marker. A rejected action
should leave all durable files unchanged. A commit error after opening the
marker must not be silently repaired. For explicit unclean recovery only,
ensure the prior process is stopped, supply the exact old/new source roster,
then allow the existing startup reconciler. There is no OS interprocess lock
and no automatic route transmission. Read-only status never repairs a store.

File format `KBNACQ01` ASCII (8 bytes), u16-LE source count (1..16),
then records: 32-byte KBTN1001 bundle pin, u64-LE replay clock, u16-LE
row-count (1..32), for each row 32-byte header ID, u32-LE canonical header
preimage length (182..16384), canonical header preimage bytes. One exact
common replay clock per roster, no duplicate source pins or trailing bytes.
Outer file max 8 MiB. KBTN1001 source pin is recomputed by the existing
bundle verifier; actual header PoW and identities validated, not accepted
from a claimed status. Separate outer SHA-256 pin must be obtained by the
operator; it authenticates bytes relative to operator expectation, not
network issuer identity or current consensus authority. Body file
`KBNBODY1` ASCII then u16-LE tx count (1..128), for each u32-LE length
(1..65536) + exact canonical full transaction preimage; max 4 MiB.
Raw response file is exact prior strict relay envelope (not synthesized or
re-encoded by runtime); pinned SHA-256 required. Input reads are bounded and
no-follow at file boundary.

The JSON result contains the exact lifecycle marker digest, independently
pinned roster, durable generation/catalog/checkpoint, resolved target stable
ID, current visible header/body counts, historical routes, source pin, and
dependency closure/missing references/next prioritized route and authority
gates. It can be consumed alongside existing native read-only wallet and
catalog adapters, without forging history. No new persistence format or
duplicate admission engine.

## Limits
32 rows per replay source set, 16 source generations per external roster,
64 durable event/candidate caps of underlying service. Only current
post-Crescendo fixed-proof capture headers; no full genesis-to-current
history bridge. The CLI handles actual input rather than a compiled replay
recipe, but this is still a bounded offline evidence intake, not networked
initial block downloading or full contextual consensus. Source resubmission
must exactly match old event bytes and independent source pins.
