# Compact evidence / trusted numeric cover: corrected actual native join

Additive source-only composition with frozen
trusted-pruning-window-cover and tn10-unified-compacted-evidence.
Previous source packages are unchanged. The prior proposed compact
adapter compared two independently derived missing-frontier arrays in
literal order; the actual final78 compact native replay proved that
their orders differed although all five missing IDs are identical.
An unordered set is the correct identity semantics here, not an ordered
consensus sequence.

The independently verified source, target, checkpoint, generation
evidence, fixed-target proof, selected suffix anchor, link count and
numeric deficits are still bound exactly. Only frontier comparison
changes: equal cardinality, exactly 32 bytes per identity, each member
occurs **exactly once** in each list. This accepts reordered identical
sets, rejects duplicate, missing, changed or malformed IDs, and cannot
remove a missing dependency or promote historical authority. The
existing opaque CurrentWait / CurrentTrustedState interfaces remain.

## Actual native result

The prior actual unified compact final78 evidence and original private
immutable source roster were reopened via the real native production
source loader, compact restore and actual Progress replay. The corrected
bridge derives the true current fixed-target proof/suffix diagnostic
again from the actual sealed source bundle; compares it to the sealed
compact/acquisition checkpoint. No current state issuer, no write to the
actual compact store, no P2P or admission.

- Actual 32 canonical captured source headers and 32 isolated original
  bodies, 78 exact candidate evidence records, 321 actual input refs.
- Source cd2ae5a93e7bf1f3b4e23f98367bac60cc5d1115ce88538c6294150275b6b99f.
- Compact digest 14aa6ca0575987a867306542214d85ca1b8a2861f936f5ee77c0b6b44ea0343b.
- Actual missing direct/frontier identities 5, selected suffix links13,
  DAA capacity/minimum deficits661/150, PMT27; actual current ordinary
  authority explicitly refused.
- **Both the original 102-file immutable compact store and all 102
  files in the verified copy remained byte-identical** before/after.
  Exact native binary SHA256
  55cf18e2617568c8cb60d284e1938b1fe1b98c8a5bbf8cfba093bda023575650.
- VM1/1 and native1/1 exact bijection controls passed, actual native
  fixture returned success with no current authorization. Checker/lint
  clean. Actual final verification receipt SHA256
  6163d8c483b56a2312cc7b7804f84e5d278231899f2c61e6c2f83647fe5046af.

## Reproduce against the prior exact compact stage

First use the previous tn10-unified-compacted-evidence source and native
test to create its independently pinned final public archival/current
candidate evidence store and roster in private scratch (do not supply
a production database). In a **fresh copied** exact prior verified
source workspace add two package members using the included manifests:
- Library package: package.blood, compact_bridge.blood, frozen
  ../trusted-pruning-window-cover/current_cover.blood SHA256
  53789303d90b7d7b72ee8eeabcd9b09157ec505b64858bcdf15dd9413696f81e;
  stage compact_fixture.blood.source as compact_fixture.blood,
  controls.blood.source as controls.blood. No old buggy proposed bridge
  or older controls are loaded.
- Executable fixture package: copy fixture.package.blood.source as
  package.blood and native_fixture.blood.entry as main.blood.
  Add both member directories to workspace.blood. Use Blood 0.0.22 and
  previous verified LLVM/clang19, dedicated private workspace TMPDIR,
  offline toolchain flags. Compile/check/lint and test the library
  controls with VM and native, build the fixture executable release.
- Given the actual prior compact native runtime directory (contains
  compact/, roster, verification.json), run:
      python3 run_cover.py ORIGINAL_VERIFIED_RUNTIME_DIR NEW_SCRATCH_DIR NATIVE_FIXTURE_EXECUTABLE
  The independent runner copies and checks all 102 source files and
  original roster hash, calls actual native fixture only on copied store,
  compares original and copy unchanged and records exact original
  generation/catalog/source and native result. No external download.
  Compiled binaries, runtime source store, roster bytes and generated
  copies are not shipped.

This additive correction validates exact retained **candidate evidence**
only. It is not a current pruning proof, historical DAA/PMT admission
or state adoption, real-network sync, or a consensus database importer.
