# UNCOMPILED proposal: explicit offline archival fixture RPC on actual unified native front

Small source-only integration proposal against verified daemon staging
baseline 345ee1c20f12aec5356cf96d8d501c06b51b4b12 (architect confirmed
wave9 863236d did not modify prior daemon source) and retained exact
receipt-qualified-chain-v2-rpc stage. No combined compiler stage
materialized, no build, no execution or listener, no deletion or
public repo change. This is a candidate patch, not a verified daemon.

Proposed single native entry command:

    blood-tn10-unified --offline-archive-fixture-rpc ARCHIVE_DIR READ_PIN REQUEST_FILE --custom450-222-only

The new narrow command-only package has Fs/Env/Stdio capabilities and
no main, network, clock, process, wallet or signing capability. It
validates an explicit marker, canonical lower-case archive read pin,
nonempty normalized Linux directory and bounded nofollow regular request
file. It derives qualified.idx, active.cp and active.wal under the
explicit archive directory. Existing exact immutable original fixture
constructor and cold ReadSession reopen still verify original Devnet/
Custom450-222 source, selected identity and physical image. This is
not a generic archive input provider or current TN10 state.

The existing single scoped frame loop is minimally refactored to take
a private optional current Adapter internally. Its prior public
dispatch_scoped and dispatch_record_batch signatures wrap Some(adapter)
and retain original behavior. The new archive-only wrapper refuses
Current route and calls the SAME frame loop with None adapter and
opaque read session. No new parser, no second storage engine, no
synthetic current lab constructor/fixture in unified front. Exact
existing 16-frame, 4096 message, 65,616 aggregate, duplicate request ID,
no-partial response and end-of-batch physical pin checks remain.
The command writes complete framed bytes to stdout only on successful
preparation. Typed per-RPC archival errors remain inside official
responses; fatal malformed/unsupported requests return no response
bytes. The current live handler never calls this Fs-bound query path.

## Static source plan — measured, not a build

All 368 exact daemon-stage ledger files and all 211 retained archive
Blood stage files plus its workspace manifest were checked. The
unified native front and original current sources match 345ee1c
baseline, pure current RPC parity/Reply and dual live handler/roster
unchanged. From 83 original daemon packages and 63 archive packages
(40 shared names), plan gives 105 unique packages with no missing
direct namespace references, unresolved dependency IDs, cycles or new
duplicate namespace owners. A preexisting split namespace is kept
exactly as it was, not treated as collision. Proposed overlay touches
only four existing file paths:

- native-node/unified_entry.blood (explicit command and help branch)
- native-node/package.blood (one narrow leaf dependency)
- rpc-parity/package.blood (existing record and qualified index deps)
- workspace.blood (unique package member additions)

101 additional files, chiefly exact already-reviewed source and
manifests, would be reused into distinct qualified-* directories;
proposed overlay size 1,417,110 bytes, NOT written as a stage.
Aliases verified blood_kaspa_tx_hash_lab→kaspa_txcodec and
kaspa_public_pow_validation→kaspa_pow. Combined archival authority
is split from exact canonical header/hash/parse/work owners; retain
distinct archive-pruning functions and daemon TN10 predecessor authority.
The coinbase compound package maps to original separated current
coinbase and coinbase-context ownership; add precise canonical direct
dependencies in new manifests. Existing archive windows/context,
bounded/current GHOSTDAG, peer-sync vs TN10 window checkpoint,
transaction, record and wire owners are reused by exact identity.
No daemon module tree replaced. Unused archive standalone peer stream,
lab current adapter, standalone main and its current fixture/test
sources are not included in new front. Current daemon current calls,
local lifecycle, peer roster and active authority unchanged by proposal.

Files:
- archive_fixture_front.blood and package manifest: proposed CLI only
- archive_fixture_front_tests.blood: proposed pure path/pin tests, UNRUN
- scoped_dispatch.proposed.blood / scoped-dispatch.patch: exact
  prior frame-loop owner with narrow archive-only entry
- native-front.patch: source-only actual native entry patch
- plan_overlay.py: static hash/identity/dependency guard and deterministic
  optional overlay generator (never writes in either input)
- PROPOSAL.json, full exact stage hash ledgers: measured static result
- TEST-MATRIX.json: required future native/end-to-end verification,
  every integration case expressly UNRUN

Reproduce the measured *static-only* plan from retained stages:

    python plan_overlay.py --daemon-stage /private/exact-daemon-stage \
      --archive-stage /private/exact-qualified-chain-v2-stage \
      --plan /private/proposal.json

No compiler is called. To prepare an actual test in a later authorized
turn with sufficient disk, optionally add --overlay-out /new/overlay.
This writes only listed additions/changes into a fresh separate
directory, never the baseline or archive stage. Review its files
against overlay_sha256, then apply to a separate exact daemon copy
and build/test in disconnected namespace. Do not apply the patch
over a newer configured daemon front blindly: verify source pins or
rebase this single command branch and manifest leaf intentionally.
The plan's graph/pin checks are not a substitute for Blood compilation
or actual process tests. The proposed test matrix is mandatory before
claiming either new command or merged daemon functionality.

No listener added, no current chain/pruning/UTXO authority, no current
block count fabricated from archive row count, no raw capture.
