# Native archived KIP21 lane proof RPC

Additive source-only Blood module for official GetSeqCommitLaneProof
(1118/1119) on verified dynamic archive scope6. Distinct from earlier
P2P snapshot reception and mathematical verification: this module
actually **generates** inclusion/non-inclusion proofs from original
sealed native branch state at request time, not preloaded proof bytes.
Constant explicit original historical floor206 from prior exact
archived p206 complete-state/proof anchor, not a claimed current
pruning point. No public peer/current virtual/pruning/admission
authority, no new storage writer or mutable state.

## Actual retained branch witness

Deterministic staged-only retain_lane_receipts in stage.py retains
existing actual checked native transition Receipt after require_commit
in the earlier original prefix and later original bounded replay.
No second full replay; previous active sequence branch already retained
and validated exact original header sequence. Public LaneWitness is
plain read-only data, not an authority issuer. Existing sealed Proof
has private receipt array, and existing opaque History binder
cross-checks exact original id,parent,DAA,blue and header sequence
against the actual branch witness, then keeps private witness data.
Genesis has no selected-parent witness. No prior frozen source changed.

Native private lane_table verifies all320 original accepting-row
witnesses: original exact header identity and canonical branch parent
and point, strict F200 selected parent chain inactivity-shortcut,
each lane ID→key and last-blue interval, active-lane root and original
KIP21 sequence commitment re-fold from parent sequence, shortcut
sequence and original payload/context digest. 213 one-lane and107
two-lane rows,427 original real lane entries; exact native compared
independent source table pin
516d16a980f2a38de517abb91854ef7061d3fe841a4fbdfb27c99d7ef70d246c.
Pin = SHA256 tag KBLSRPC1 + LE64 original320 count and each
LE64 row, point id32, LE64 parent and shortcut row and blue score,
lanes root32, payload/context digest32, parent seq32, shortcut seq32,
header sequence32, LE64 sorted lane count and each key32/tip32/
LE64 score. Original source references from pinned actual earlier
original branch math, not RPC response fixture bytes. This is a
local provenance pin, not a new consensus commitment.

## Generated original SLO proof bytes

Generic bounded <=64 leaf pure proof generator (actual original
archive has only1/2 lanes, separate synthetic empty/depth256 cases).
Sort unique nonzero leaves. Height-specific canonical empty sibling
hashes; collapse singleton subtree. Iterate target path from root,
compute sibling subtree roots only on present branches, exact original
bitmap little-endian depth, key big-endian bits, ordered nonempty
siblings from root to terminal. Full terminal for exhausted
leaf depth256 or empty branch, collapsed inclusion (tag1 + depth),
foreign collapsed non-inclusion (tag2 + depth + foreign key/leaf);
no invented lane tip/score on missing key. All unused/deeper bitmap
bits set to1 as original Rust prove. Earlier prior reconstructed
transport proof may have zero tail bits accepted by verifier; new
proven canonical original generator response deliberately differs
only where ignored bits are normalized. For every native generated
proof invoke independent existing Blood proof_root verifier, compare
exact sealed lane root and re-fold sequence to actual original point
header. Strict parser rejects invalid duplicate keys/proof bytes.
No actual proof import or current availability.

The scope uses actual physical forward/reverse archived selected
chain map: active high320 has42 selected rows at/after explicit
archive floor206, inverse211 has2. Check floor and target physical
map IDs/heights and exact original selected path including floor.
No normal live RPC endpoint. Genesis, unknown/not-selected/old high
after inverse, below-floor selected203, malformed request and stale
or wrong route fail closed. Actual selected branch row319 sibling
is not selected, even though original retained source fully verified.
Proof request accepts exact 32-byte key and point; official
response laneTip/laneBlueScore optional only if present.

## Compiled original Rust exact proof differential

reference.py pins and extracts actual original Rust
SparseMerkleTree::prove, child_branch_key, SmtStore trait; exact
original OwnedSmtProof parser/serializer/verification and original
hash/domain definitions from prior verified original snapshot
reference stager. Uses only independent semantic local BTreeMap
branch/leaf store materialization from same mathematical source
vectors. No Cargo dependency fetch, no full original Rust node,
RocksDB import or current consensus. Original compiled prove()
and verifier, original golden BLAKE3 domain adapter checks, compare
all182 exact canonical proof vectors:176 genuine archived
selected-query occurrences and6 synthetic empty/singleton/deep
terminal controls. Output SHA
83feba68f96544afd094cbc84d68a9a550cc11312dfaa2dd9a4aaa4ecb683530.
See RUST-REFERENCE.json for exact source method and result pins.
Independent Python oracle re-folds entire known original320 lane
root/sequence/selected shortcut and reconstructs canonical proof
without using native outputs. Native live RPC responses are compared
separately to this exact oracle and compiled original proof bytes.
Native VM/native pure checks include corrupt sibling rejection.
Original proof-source mapping in RUST-MAPPING.md.

## Reproduction and scope

Requires existing verified Blood0.0.22 compiler/LLVM19/Clang19 and
Rust reference rustc1.85.1 (bootstrap enables original source
features), Python, original protoc or vtkprotoc-pv5.13, curl h2c,
private user/network/PID namespace, exact original public archive
and previous pinned source packages. Optional byte-identical
reference peers from prior tested native stage, not new public peers.

```sh
python verify.py --blood /verified/blood --rustc /verified/rustc \
 --scratch /private/new --receipt /private/verification.json \
 --capture /private/actual.json
```

LANE-ORACLE.json is plain inspectable independently original
source-derived table/proof/response summaries and expected hashes,
not captured original or actual RPC traffic. RUST-REFERENCE.json
is exact compiled method comparison receipt. No opaque compressed
or raw actual capture distributed. Current Testnet-10 proof/pruning/
virtual/state/admission authority remains explicitly absent.

## Measured actual native verification

Actual upstream native reference producer PID749 and one same
verified archive depth/reference virtual/state/reader PID750
exchanged exact459 application frames. Two actual downstream
isolated acquisition sessions each negotiated146 precise native
application frames (26 requests,120 replies), verified original
complete archive and re-opened exact scope6 physical joint state.
The same actual native archive receiver PID1670 high and PID2325
inverse served the historical RPC. 119 remote response absence
checks in requester binary and local original input before receiving;
independent original local row319 complement only after actual
exchange. Native original lane table all320/427/213/107 exact in both
processes, pin516d16a980f2a38de517abb91854ef7061d3fe841a4fbdfb27c99d7ef70d246c.

All21 independent real curl h2c gRPC connections passed, 186 exact
official protobuf response envelopes: 176 newly generated native
lane proofs (83 inclusion,93 non-inclusion) and10 exact typed
archive refusals. All42 active selected high rows at/after floor206
and two inverse rows, four lane keys each. High168 proofs,
81 inclusion/87 absent; inverse8 proofs,2 inclusion/6 absent.
Original canonical terminal counts: 83 collapsed inclusions,
54 collapsed-other foreign-key non-inclusions,39 Full empty-
subtree non-inclusions from actual two-lane tree. Every actual
received official envelope separately parsed and proof root/optional
lane result and metadata re-folded to exact original header sequence,
not merely compared bytes; independently source-derived exact proof
bytes also equal compiled original Rust prove()/serialize and
verify. Compiled original differential 182/182 (176 actual
archival query occurrences plus6 separate pure synthetic controls).
Gen/nonselected/unknown/pre-floor refusals typed, seven stale/current
route, malformed-after-valid, bad key and current notification
streams returned zero application replies. All108 high or156
inverse physical scope6 state/map files and prior43 state/proof
files byte-identical to verified independent physical oracle on
every actual query. No current virtual or pruning authority.

Two original retained source changes isolated within staged copy.
Three VM and three native lane-proof tests passed; four external
compiler privacy refusals. Four package check/lint passes (five
inherited graph/accepted source read-borrow advice; zero new
findings). Fresh exact405 staged source files. Native requester
50723a2bd097d8aa2924287ec078bed2a9c42d49fbaeb8bee26482034301bf6e.
Actual private raw capture762778 bytes SHA256
46d692e7cd16483f75f55be9407efa28e025f6f539636c84fa69d00df96b367f
withheld; no opaque or raw capture distributed. Sanitized
VERIFICATION.json describes actual proofs and counts, exact
original-source independent oracle and Rust reference comparison
with reproducible rerun command. No current sync claim.
