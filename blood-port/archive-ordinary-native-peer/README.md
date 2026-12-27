# BK-IVY-RECONCILE-002 — actual native archived header receiver

Current-main integration reference: `710247d00ca69467d54028f7099cfb6746b304d7`;
ARCHITECT blob `323fd05d68b30f0924dda95e9a562fb38e481876`; Rusty Kaspa v2.3.0
`2607c4629fe3eddad4e957247c6955358fc96e04`.
Parent PR113 exact head `6626d58d016e607c9891c449b4fa30fb456a8aba`,
merged `81224dd998f9dd5dfc599691532536b8e5f985b3`.
Tested source base is the 710247d merge above; latest inspected publication
base is `5585c12404207f883564155785bf525d681a0f80`. All 39 direct stage/authority/locator source pins
still match exactly. Since da00e874, four new commits added 88 paths and
edited only root README. No tested source inputs changed.

Current main now has two related architect integrations:
`archive-dynamic-locator-resume` verifies actual isolated scripted reset
negotiation, and `archive-dynamic-locator-admission` verifies the stable
v11 scripted fixture and independent complete archival state validation.
These are complementary and partly overlap the locator glue; do not
claim their reset or state acceptance work as a second BK002 achievement.
They use a scripted fixture peer and retain original ordinary receiver
behavior. The distinct scope of this package is the accepted scoped
ordinary decoder and actual existing native source-qualified peer in
both v10 and v11. It is an opt-in reproducible stage, not a competing
canonical negotiation implementation; future canonical integration should
keep the strongest shared locator path rather than duplicating it.
Original Custom450 skip-PoW archive only, non-network dedicated archive-lab
identities, literal loopback in isolated Linux network/PID namespace.
No live/public peer, current admission, new state-store authority or funds.

## The actual code path

Stage the existing main `archive-live-dynamic-receiver` and canonical
archive provider. Producer and same-running stateful provider run the
previous genuine original archive setup and offer its bound peer service.
The independent native requester gets only its old KBDLOC01 local prefix
(rows1..211+genesis) and a loopback port. It first opens its original
body-bearing verified local archive authority, then binds those same 212
canonical headers to the independently pinned #115 source locator.

`receiver.patch` replaces the former direct generic header decode with the
exact accepted scoped ordinary decoder hunk from merged #113. It replaces
the actual existing locator negotiation loop with the **exact published**
`archive-source-locator-resume` Journey; no new locator algorithm/status
vector is invented. Its result denies current and transmit-header authority.
Header/body graph query remains independently scoped to existing pinned
archive local proof, same dedicated archival peer, same proper bounds and
guards, not a promotion of false locator flags. Existing header graph/body
validations, candidate and current-state guards unchanged.

`peer.patch` adds the explicit 10/11 dedicated identity handshake to the
existing native peer implementation and retains prior v11 wrappers. It
does not replace the stateful provider or server. The peer build deliberately
uses the original frozen 385-file parser graph except two changed files;
requester builds from the separately pinned 390-file integrated graph.
This avoids giving the independent sender the new receiver parser.

Local-archive peer uses original row211→320 range with 112 headers
(24/24/24/24/16 chunks, 5 ACKs, Done) and original subsequent body behavior.
Existing graph width 24/chunk, cumulative 128, 12 frame-loop and 512 node
limits remain unchanged. This does **not** claim to receive a 1,025-header
socket chunk through the smaller bounded lab. Prior merged #113's distinct
structural boundary and independently tested ordinary 1,025/generic and
Antipast 1,024/cumulative 4,096 limits are preserved in their scopes.
The immutable peer does not produce an empty locator reset. The actual
requester calls the integrated #115 reset-capable adapter; reset scenarios
are separately tested from the published original modeled source (fresh
small VM/native and 212-header native pass). No injected changing historical
sink is needed or credited.

## Reproduction

Use complete local original pinned source plus the materialized exact
current-main blood-port tree under the same root (existing generators need
original Rust source and public archive files). Use verified Blood0.0.22
with native LLVM/Clang19 and original protoc 3.13.0 for the provider's
pre-existing source fixture pins. Use fresh separate output directories;
do not point at any node/current state. Existing source-only package stages
are reused and validated by exact SHA ledgers. Example path placeholders:

    python3 -B stage.py --repo "$FULL" --stage "$WORK/peer" --net "$WORK/peer-net" --smt "$WORK/peer-smt" --peer
    python3 -B stage.py --repo "$FULL" --stage "$WORK/receiver" --net "$WORK/receiver-net" --smt "$WORK/receiver-smt"

If materializing original reference and published current source packages
separately, pass explicit --locator and --ordinary paths to the exact
published packages. The 22 main source fingerprints and all17 architect
package hashes are independently enforced; exact staged 385/390 files
must match frozen ledgers.

Before regenerating/test-oracle work, restore the original historical
transaction replay checkpoint into the **private hydrated checkout** with
its own existing `historical-transaction-replay-later/materialize.py`
source materializer. The generated source receipt must match SHA-256
`4e9fe9cb463c31e93ad651c150f523a7cdb58bc8c0aab03aa3165b121b6a2bec`
(22,321,689 bytes), never use an invented replacement. Keep those restored
fixtures out of the source-only package.

Regenerate producer inputs with original main
`archive-live-smt-ibd-state-loopback/generate.py --emit` and independent local
prefix plans with `archive-live-dynamic-receiver/generate.py --emit`, using
original protoc3.13 on PATH. Verify all source-derived input SHA digests in
PEER-SOURCE-RECEIPT.json before actual native process launches.
Build the original producer and same-running provider from peer stage, and
independent native requester from receiver stage:

    cd "$WORK/peer"
    blood --db "$WORK/peer-db" build kaspa.archive_smt_full_server.main --release -o "$WORK/producer"
    blood --db "$WORK/peer-db" build kaspa.archive_live_smt_client.main --release -o "$WORK/server"
    cd "$WORK/receiver"
    blood --db "$WORK/receiver-db" check dynamic-receiver
    blood --db "$WORK/receiver-db" test dynamic-receiver --engine vm
    blood --db "$WORK/receiver-db" test dynamic-receiver --engine native --release
    blood --db "$WORK/receiver-db" build kaspa.archive_dynamic.main --release -o "$WORK/requester"

The previous exact #115 source tests run with original shipped test.py
and original pinned archive. `derive_reference.py` independently reconstructs
original header and selected locator messages from the pinned public Rust
source and official protobuf schema; the resulting digest-only frozen
REFERENCE-DIGESTS.json excludes complete raw wire messages. The underlying
generator can produce a private exact frame roster, not for publication.

The actual native QA wrapper reuses the previously pinned existing
main dynamic archive verify_live.py harness. Execute it under a fresh
Linux user/network/PID namespace (no external route):

    outer=$(readlink /proc/self/ns/net)
    unshare --user --map-root-user --net --pid --fork --kill-child=KILL python3 -B verify_actual_receiver.py       --original-harness "$FULL/blood-port/archive-live-dynamic-receiver/verify_live.py"       --outer-namespace "$outer" --producer "$WORK/producer" --server "$WORK/server" --requester "$WORK/requester"       --inputs "$WORK/inputs" --plans "$WORK/plans" --run-root "$WORK/run"       --receipt "$WORK/actual-receipt.json" --capture "$WORK/actual-wire.json"

`audit_capture.py` independently compares all actual frames (and actual
binary/source identity) with the existing pinned original fixture. The
independent original-source reference suite verifies generated locator and
header bytes against the fixture after generation, not treating them as
new observed traffic. `local_preflight.py` tests exact invalid source
before any loopback connection. Raw archive fixture, wire capture,
generated databases, process output files and binaries stay local.

See actual test report for confirmed results and limits; the source
stage/README alone is not a native/socket result or score.
