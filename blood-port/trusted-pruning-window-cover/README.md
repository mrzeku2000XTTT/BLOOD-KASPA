# Trusted pruning metadata: exact sampled-window cover and archived wire validation

Blood 0.0.22; Rusty Kaspa 2.3.0 commit
2607c4629fe3eddad4e957247c6955358fc96e04. Offline source-only
extension to the exact frozen scalable pruning proof package. **No
current non-genesis authority, consensus import, public P2P, mining or
funds operation.** The positive source is the original public
Custom450 Devnet **skip-PoW** archive, not TN10 or mainnet.

## What was implemented

- From the independently pinned 3,056-row canonical archive source
  (27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2),
  rebuild the complete prefix through the specified original relay. Verify
  actual canonical hashes, all earlier direct-parent identities,
  topology/antichains, actual per-block compact work, recomputed GHOSTDAG
  blue scores/work, exact DAA score, sampled-target bits and PMT from the
  actual known history. Reuse the pinned previous scalable GHOSTDAG engine
  and exact sampled integer arithmetic; no new nonce computations.
- The caller specifies an actual archival point and actual original relay.
  Require relay header declares that pruning point and selected-parent
  ancestry connects it. Treat the relay as the **specified single-parent
  virtual perspective**, not a recovered original virtual state. Require
  actual virtual blue score (relay score + 1) meets the original
  anticone-finalization depth 450. Original source configuration explicitly
  uses K20, F200, 32/16 DAA length/minimum, sampling2, 27 PMT samples at
  rate10, 1 BPS and activation0.
- Derive pruning point and exact anticone from the original DAG ancestry.
  Sort anticone by work/hash, with the pruning point first. For each,
  reconstruct the full consecutive DAA window cover: include every
  mergeset in selected-chain walk until the sampled window is covered,
  including selected parents of sampled blocks (Crescendo rule). Include
  inclusive K+1 selected-parent legacy metadata path, stopping before
  the genesis/ORIGIN parent. Compute minimum work of seed metadata union.
  Traverse original known parents breadth-first from the point/anticone,
  retaining all contiguous blocks at/above that work floor. Finally
  derive the nonoverlapping selected-chain header-only tail with the
  point's selected parent as sequence context and F200 cutoff, including
  the cutoff block (or stopping at genesis).
- Recompute **exact sparse pre-prune GHOSTDAG metadata**: score/work,
  selected parent, ordered blue/red sets and anticone-size updates for
  every retained row. The sparse map includes selected parent, newly
  merged blues and inherited blue peers affected by those blues, with
  their final anticone counts. Normalize map order by raw hash.
- Opaque TrustedCover / CheckedCover objects seal the independent
  source and cover identity. verify_archive_metadata accepts actual
  pinned-schema V11 metadata chunk payloads, decodes using the earlier
  strict wire parser and compares full canonical headers and every
  pre-prune raw metadata value. Checks complete expected membership across
  separate chunks, rejects missing/duplicate rows and altered selected
  parent even when a new wire digest is supplied. This examines original
  raw metadata, not the lossy post-prune linked metadata.
- The protocol's DAA cover is **not automatically a complete PMT history**.
  Report exact missing full-metadata PMT sample identities for each
  owner, not simply an unverified boolean. A header-only tail is not
  GHOSTDAG metadata. Do not synthesize absent cache records. Complete
  original archive context is available independently for these tests;
  the reconstructed wire package is not itself permission to import.
- CurrentWait from inspect_current checks an actual opaque fixed-target
  TN10 bundle and independently expected source pin, rederives selected
  suffix/window deficits, exact absent predecessors and declared pruning
  point visibility. Actual ordinary current proof and independent
  historical/processing context are unavailable, therefore
  authorize_ordinary always returns MissingAuthority. Reserved opaque
  CurrentTrustedState has no issuer. No caller flag, candidate store,
  checksum or archived skip-PoW metadata can become current authority.

## Genuine original historical fixture results

Independent Python oracle opens and authenticates the pinned original
public compressed source (SHA256
b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970),
checks canonical preimages against the independently pinned complete
header source, recomputes set-based GHOSTDAG and its sparse update maps,
builds each sampled window directly from the entire selected-chain stream
(rather than native inherited-cache update), and verifies all actual
compact bits and PMT. In all 1,053 original rows (including genesis),
1,019 actual nonfallback retargets validate. Native exact metadata and
full cover digests agree independently. Original pre-prune metadata
is reconstructed with the pinned official protobuf schema using protoc;
**not an observed peer proof or captured metadata payload**. Wire chunks
are deliberately in reverse map order to test identity mapping.

| Actual archive point → relay | History rows | Point + anticone | Consecutive DAA cover | Legacy | Retained metadata | Header-only tail |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 206 → 657 | 658 | 7 (six anticone) | 68 | 28 | 77 | 43 |
| 602 → 1052 | 1,053 | 1 | 65 | 21 | 67 | 44 |

- Point206 original owners in exact order: 206,204,205,207,208,210,209;
  lowest metadata blue work 75,787,186, cutoff genesis.
  Missing PMT metadata 91 sample occurrences across seven owners, 13
  unique identities, 11 absent even from the header-only tail.
  Exact cover digest 19fd25b3dd5c848defc00f9e409f1a547da62ca22ea0ad0d47e6d50860fff75a;
  reconstructed V11 chunk bytes 58,522, wire pin
  4b0f8ddbde6d81e1448166bd2fb605634086a0ca151945341872c6d7f4c0778b.
- Point602 cutoff original row401, minimum blue work 290,733,979.
  Actual PMT window 27 samples, 20 absent full metadata identities,
  16 absent even from the tail. Exact cover digest
  abf7aecf8d48b41bb66a3f8290464c682a2007700f2f85dafc6c2381690a8801,
  reconstructed V11 chunk bytes 51,164, wire pin
  8bd11400e9b8b773a042b09ff7c085dd4acc0233c6074ecb7220e9c82d153b04.

These omissions are for the explicit historical 1-BPS tiny-DAA config;
they are not a claim that a current Kaspa peer fails to supply enough
metadata. Current TN10 normal DAA range is much larger. Neither exact
archive-derived DAA cover nor the existing actual isolated configured
TN10 genesis proof authorizes an ordinary current history.

The separate VM/native actual current header test uses original public
TN10 row0 with a measured valid declared-target proof; its point
640d362f902a8e47d751f41114261adf63347495ca829e9324a64de54d7177a5
is absent, three external direct predecessors are missing, the selected
suffix has zero links, and deficits remain DAA capacity661/min150,
PMT27. Independent wrong pin and wrong target are refused. The optional
compact consumer sources (suffix .blood.source) are maintained separately
to stage into the existing sealed actual compact-evidence workspace.
They consume only the actual reopened View and independently expected
source/compact digest, tie the rederived history waits to the already
verified acquisition checkpoint and retain every state barrier. The
fixture checker is for final actual 32 visible/32 isolated/78 evidence,
321 input refs; the separate native compact verification receipt is
issued by its integration owner, not this core runner.

## Remaining missing evidence, acquisition proposal for approval later

Current captured 251-header bundle has actual fixed-target PoW but lacks
the common declared pruning-point header, five unique external direct
references, 41 unique higher-level references, selected chain/status,
complete historical numeric context and accepted-past state. Earlier
isolated official v11 reference returns only configured genesis proof and
empty UTXO; it explicitly refuses genesis trusted data and SMT, so it
cannot provide the ordinary positive case. A REST single-header lookup
or RPC GetBlock would **not** fill these requirements. Do not use a
self-asserted root, invented descendants, or synthetic archive replay to
substitute.

A useful next reference acquisition would use a **user-authorized,
already independently synchronized official Rusty Kaspa v2.3.0 TN10
reference node**, preferably user's own local read-only/test environment.
No production wallet, mining or payment is required. Ask for authorization
and verify exact network/genesis, node version/commit, actual point,
chosen relay, processing-pruning checkpoint/current defender, point roots
and selected history from the trusted local reference. With one
authenticated read-only archival export or narrowly isolated v11
protocol session, capture:

1. actual relay header with blue work and latest ordinary pruning point;
   RequestPruningPointProof (48), complete ordered proof chunks (64/65).
2. RequestPruningPointAndItsAnticone (40), actual pruning-point list,
   trusted metadata chunks (66/67), full point/anticone bodies (51),
   ordered header-only chain tail and required continuation/done (56/37).
3. Actual selected-parent ancestry and full DAA/PMT contents from local
   reference's validated historical database (including metadata before
   pruning where needed), trusted pruning/accepted status and canonical
   active header/body sequence. Explicitly capture missing references
   and distinguish pruned/unknown from available. Match the relay and
   reference clock/activation configuration, not just header claims.
4. Exact matching ordinary pruning-point UTXO snapshot (44, 25/33/34)
   and KIP21 sequence-commitment SMT state (59, 60–63), including exact
   selected inactivity shortcut, metadata and complete root samples,
   checked against the same independently known canonical point.
   A separate independent snapshot of the authenticated local defender
   enables proper current MLS/finality comparison. Persist exact raw
   envelopes, point and reference checksums/provenance; keep the
   captured immutable artifact private until the user approves release.

A public peer's raw proof is hostile input, not trusted authority, and
a reference content hash by itself does not establish provenance. This
proposal is **not executed**, and no new public connection was made.
Bound current capture/replay before requesting any data; existing
prototype geometry/metadata limits remain smaller than a mature current
TN10 proof. Real proof/state validation and import must still pass the
independent authority gates and expand appropriate bounds rather than
blindly promote the capture.

## Reproduction, source references and limits

Run generate.py --check (the previous exact compressed archive source
materializes automatically). Requires available official schema
compatible protoc or vtkprotoc-pv5.13, no download. Dedicated workspace
TMPDIR and verified Blood 0.0.22; native LLVM/clang19 environment.

    python3 run_tests.py /path/to/blood vm
    python3 run_tests.py /path/to/blood native
    python3 run_tests.py /path/to/blood privacy

**VM 1/1, native 3/3, check/lint zero, four external package privacy
refusals**. Native additionally compares exact archive cover and raw
metadata wire against the independently reconstructed original header
context, refuses correctly encoded corrupt selected-parent metadata,
duplicate/omitted chunks, invalid relay and source pin. No full
transaction/UTXO replay in this module; earlier separate state packages
cover original archive bodies. VM uses real current captured header
only; native archive runs are intentionally native-scale. Private tests
refuse forged archive cover literal, private digest oracle, forged current
state literal, and foreign current report write. All earlier source
remains unchanged. Original source bound 3,056 rows, per proof prior
4,096/65,536; metadata verification up to 256 chunks, 128 items per chunk
(prior strict decoder) and 16 MiB total raw payload. This does not port
production live retention DB, activation transition history or an
ordinary current full-state checker; no genuine such input is available.

Primary pinned source:
- https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/pruning_proof/mod.rs
- https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/window.rs
- https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/ghostdag/protocol.rs
- https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/model/stores/ghostdag.rs
- https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/traversal_manager.rs
- https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/flows/src/ibd/flow.rs
- https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/p2p/proto/p2p.proto
