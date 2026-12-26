# Unified native Blood offline readiness status

Small actual native process-level CLI composition, **not a monolithic
synced node or current admission gate**. It uses only two actual
independently verified Blood role executables:

- Frozen archive-scope7-cold-inverse cold-reader native status command,
  exact SHA256 dbcbd54751979e80d97e65e2c4764d0e7d203a5945d8f39fed13eb55e8ec76c8.
- Frozen tn10-unified-state-readiness actual current state-readiness
  command, exact SHA256 f51be6db4922a993c3e7a70b68a2669d938843361228517f6634da0e97781c98.

The native composer issues three fixed read-only child commands (two
cold archive status and one current status) via pinned Blood's native
Process.run_bytes with bounded 64KiB output, 120s timeout, explicit
empty environment, exact allowed binary and roster pins before/after,
no shell, no arbitrary executable role. Controlled private authorized
regular-file copies are used in the verification harness. The hash
checks are not general hostile-filesystem TOCTOU protection; the
artifact paths/directories must be stable and independently authorized.

The cold status children reauthenticate the existing original mixed
source and original active scope7 joint generation without redial or
archive reacquisition. The current child reopens the actual independently
pinned current32 capture state and existing configured genesis and
runs the prior native typed state-readiness validation unchanged.
The composition uses std.json's bounded parser, recursively rejects
duplicate keys, checks exact required identities, counters, flags and
current refusal fields, emits a single structured status with separate
archive high/inverse and current candidate sections. No new consensus
checks or proof issuer. Source match is deliberately fixed to this
prior current32 capture; unknown profiles/roles fail closed. Root
comparisons never substitute Custom450 state for Testnet10 authority.
No new current admission capability.

The standalone native command:

    reader status PINNED_COLD PINNED_CURRENT LOCAL OLD_PREFIX OLD_PIN FRESH_PREFIX FRESH_PIN ROW319 HIGH_PREFIX HIGH_PIN INVERSE_PREFIX INVERSE_PIN TN10_PREFIX ROSTER --offline-readiness-only

Requires existing actual independently generated and verified role
binaries and actual prior archive/current source state. Do not use
arbitrary executable paths or real node databases. A fresh compile
must match the exact role pins, otherwise this fixed lab mode refuses.
Reproduce from the prior packages' source-only native verification
recipes; retain the independently verified actual prior isolated
artifacts. This package never reacquires or generates an archive or
current state. In this directory:

    python verify.py --blood /verified/blood --scratch /private/new --cold-bin /verified/cold-reader --current-bin /verified/blood-tn10-state-ready --cold-run /private/actual-cold-run --cold-receipt /private/cold-verification.json --local319 /private/local319-archive.bin --current-prefix /private/current32/node --roster /private/expanded32.roster --receipt /private/verification.json

Package source only, no captured wire bytes, opaque files, actual
node database or role binaries distributed. VERIFICATION.json contains
inspectable actual native status (not raw network traffic) and exact
prior independent receipt/source pins. No public peers, no state
write, no current sync/virtual/pruning adoption, no funds or keys.

## Measured actual native verification

Nine fresh process-level native CLI cases under private network/PID
isolation. Two complete actual native compositions PIDs2 and20
each invoked separate cold reader processes PIDs3/4 and21/22,
plus the actual current32 native state-readiness role. No network
listeners. All382 copied authorized files, all original high108,
inverse156, four receipt files and current109 files unchanged.
Native status:
- Scope7 Cold original high row320 reports 422 UTXOs and selected
  height108, independently bound exact root and active generation
  f8b70978690314bdcb0b5b1cc77378c94d0cd0d1c1f99af0e2b8d866cb044ddc.
- Inverse row211 reports203 UTXOs and selected height68, exact
  generation 07f54866b3969de4ecf8230d6cc1cfd0ae90d3eed15a2e4083cf833c19f86457.
  Both same independently verified mixed source identity, old
  recorded11 and new recorded97, 158 actual recorded observations.
- Actual separate current32 capture: 32 visible headers,18 isolated
  bodies,64 candidate evidence and216 original input refs. Exact
  typed existing blocking reason MissingCurrentPredecessorAuthority,
  MissingPoint and UnadoptedPruning; one exact missing authenticated
  direct source ID; configured genesis review positive but no current
  activation. Current readiness stays false even with positive
  archival read-only readiness.

Seven native negatives refused wrong role, stale high and inverse
pointer, wrong fresh receipt pin, old inverse action, wrong roster
and current genesis corruption without any success status or mutation.
Check/lint clean; VM2/2/native2/2 malformed/duplicate/authority
parser tests; three external compiler private shape/execute/join refusals.
Native composer SHA256
214a01604f2062d28f928315cd37eea78dac25728fd454a3c18fd46237a7714f.
