# Scope7 cold mixed historical RPC readiness, high/inverse comparison

This distinct read-only executable revalidates the prior actual recorded
mixed source and cold receipt, then reopens the exact independently pinned
scope7 active joint map/UTXO checkpoint from an authorized copy. It does
not re-dial the acquisition peers and never creates an all-live Acquired
or current-state authority. It does not run a write/rollback action.
Stage-only changes remove candidate and joint publication methods,
inverse entry/API and all existing outbound acquisition code in the root
package. It adds only bounded localhost gRPC service. Prior actual
cold inverse and mixed RPC packages remain unchanged.

Before every real connection and after closing each, the ColdQueryAudit
internal preflight checks both original sparse and complete fresh recorded
active pointers, immutable receipt file SHA, source local prefix and
independent local row319 file, and exact joint active generation, full
physical state root and selected map. No exposed receipt constructor.
The new query view, receipt revalidation and service remain private.

Private scoped path:

- /blood.archive.v1.ColdMixedArchive/MessageStream_<active_generation_hex>
  reuses original Kaspa official historical GetSink/GetSinkBlueScore,
  typed GetBlockCount/GetBlockDAGInfo refusals and exact
  GetVirtualChainFromBlock accepted path/IDs, where supported.
- /blood.archive.v1.ColdMixedArchive/ReadStats_<active_generation_hex>
  uses the inspectable separate cold_stats.proto schema. Native exact
  original checkpoint and chain metadata, original content and distinct
  mixed provenance, old recorded and complete fresh receipt hashes,
  158 revalidated recorded events, no re-dial and read-only flags,
  summary hash over fields1..36 and 38..51 (domain KBCSTAT1).
  Not standard current node RPC. Current virtual/retention unavailable.

Both archived high320 and inverse211 views are independently rooted and
bound to their own active pointer; chain history returned by V1 is the
original archived selected path/accepted-past state, not current
virtual-chain data. Inverse does not turn the available historical high
body into a current accepted block. Original high and inverse typed
disk files, both receipt generations and their separate read-only copies
stay unchanged. Wrong active generation, wrong fresh receipt and old
inverse action refuse before a listener opens.

## Reproduce

Run the previous archive-scope7-cold-inverse package's measured native
harness as documented there on an isolated private workspace and retain
its actual complete recorded receipt, actual high/inverse physical
state and independent receipt report. This package requires those
authorized actual run artifacts, not a synthesized record. It does not
publish them. The prior source-only recipe can produce fresh observed
artifacts; this package never re-runs acquisition itself.

    python verify.py --blood /verified/blood --scratch /private/new --prior-run /private/actual-cold-run --prior-receipt /private/cold-verification.json --supplement /private/local319-archive.bin --receipt /private/verification.json --capture /private/actual-query.json

Optional --cold-base and --rpc-base verify exact existing staged source
ledgers. Without them stage the exact prior source packages. Requires
pinned Blood0.0.22/LLVM19/Clang19, Python, protoc, curl HTTP/2 and private
network/user/PID isolation. New observed response capture stays private;
only source and sanitized verification receipt/summary distributed.
No new opaque or raw capture. Original Custom450 archive skip-PoW only;
no public peer, current sync, signing, funds, current virtual/pruning
authority or current state mutation.

## Actual measured result

From Network's previously independently verified actual cold run, copy
only exact original receipt/state files. No acquisition was launched.
Original scope7 high321-row archive active row320 had 108 files,
root 7524f943ed2312e2395236e0b86ce33a59ba7b225a71650a554f0e2f6ea693c1,
generation f8b70978690314bdcb0b5b1cc77378c94d0cd0d1c1f99af0e2b8d866cb044ddc.
Inverse row211 had 156 files (including retained immutable prior
generations), root 77a22f8a1310c90ef3133deaa228c9a40c5f3d8e32afa0acb6ce2620a39c0f38,
generation 07f54866b3969de4ecf8230d6cc1cfd0ae90d3eed15a2e4083cf833c19f86457.
Same independently validated mixed identity, same old recorded pin
35b1272d3bb3a7eb916584f038d2b6154bec43e11d854b4057c7267c395f75d3,
same fresh complete recorded receipt
644a7807b4cff68ff3187a099edd28a55fbd696bf456009c2dbb261b777b1dc6,
158 events, 11 originally recorded plus 97 recorded after the fresh
process. Actual separate cold RPC PIDs6 and85.

All12 actual separate curl h2c connections,16 exact independent
protobuf responses (including four typed unavailable-current-virtual
errors and four explicit custom cold readiness responses), six zero
reply current/wrong-generation streams. Four further native
preflights refused stale high/inverse pointer, wrong fresh pin and
old inverse writer action before listeners. At every socket, all
actual original and copy high108/inverse156 state files, four original
and copy receipt files, local/complement bytes unchanged. No P2P
connection and no external listener. Compare exact high→inverse:
422→203 UTXO rows,109→69 selected IDs,215→68 selected-chain accepted
IDs. V1 high low211 start adds40/147 accepts; after inverse, high320
start removes40/adds0/accepts0; row319 was a local-only side companion
and not selected high. All source verification and physical root/map
were independently reconstructed from original public source before
read-only query. This is not current network sync or adoption.

Fresh exact413 staged source files; check/lint pass (four inherited
graph advice, zero new), VM3/3/native3/3 stats and cold pointer tests,
six external compiler privacy/removed-writer refusals. Native reader
ef46ca352961bd78eed0bd49c02da477047f0e5d2caed73a40a0cfc964eacfc5.
New private observed query capture186,748 bytes SHA256
35f65b33261112a145f56d6f63a3baa177f6364a4e798e42ffb7640235bce05c
withheld. Prior actual cold receipt/source artifacts stay private.
