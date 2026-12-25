# blood-state-lab — native offline public fixture CLI

Actual Blood executable entry `kaspa.node_state_cli.main` for the
previous callable **node-state-replay-service**. It is deliberately
**PUBLIC FIXTURE ONLY**: standalone native command line, actual durable
state and WAL, but no live chain, listener, peer sync, RPC, wallet, keys,
signing, mining, external auth provider or full consensus admission.
Reference remains pinned Rusty Kaspa v2.3.0
`2607c4629fe3eddad4e957247c6955358fc96e04` and Blood 0.0.22.
The source contains only verified, historical published Schnorr witnesses,
synthetic later checkpoint/accepted-past source claims, exact independent
initial/final MuHash roots and pinned original portable intent.

## Run the native executable in a fresh private scratch directory

Create the directory and `cd` into it **before running**. The executable
takes no filesystem path arguments. It uses only the three reserved
relative names:

- `blood-state-lab-v1.snapshot`
- `blood-state-lab-v1.wal`
- `blood-state-lab-v1.intent`

Never use an actual Kaspa node or other production directory. Existing
files (including symlinks) at any of the three reserved names cause init
to refuse, not overwrite them. It uses the prior private single-writer
canonical path contract and actual stable-write journal primitives; no
concurrency/path race protection, automatic partial startup repair,
user-supplied arbitrary checkpoint state or actual RocksDB. Incomplete
initialization and uncertain journal outcomes are refused, not silently
cleaned up. Preserve those files or use a new empty scratch directory;
no deletion/reset option. All subsequent commands require the original
exact pinned retained intent, loaded by bounded no-follow regular file
read. No trust claims, custom paths, transaction bytes or custom root
arguments are accepted.

```sh
BINARY=/absolute/path/to/blood-state-lab
mkdir -p /path/to/private-empty-lab
cd /path/to/private-empty-lab
"$BINARY" --version
"$BINARY" --help
PIN=$("$BINARY" --fixture-pin)
# PIN is the independently fixed fixture intent digest below.
"$BINARY" --offline-lab init
"$BINARY" --offline-lab status initial
"$BINARY" --offline-lab replay "$PIN"
"$BINARY" --offline-lab status replayed
"$BINARY" --offline-lab replay "$PIN" # exact retry, no extra WAL write
"$BINARY" --offline-lab inverse "$PIN" --authorize-inverse
"$BINARY" --offline-lab status reverted
"$BINARY" --offline-lab inverse "$PIN" --authorize-inverse # exact retry
```

PIN: `dcc0871a862f4d8ee77d3ab48f150996e530e92b675856252444dfd4bc36bba3`.

- **Init:** calls actual service initialization on independently fixed
  public initial root/witness and synthetic checkpoint claim, then
  durably retains canonical fixture intent. Initial state revision 0.
- **Replay:** explicitly offline and exact pinned digest required; service
  reconstructs the retained original physical image, checks the actual
  linked published signatures in synthetic later contexts and exact
  root/state transitions, and commits their entire bounded replay as
  one WAL frame (revision 1). No external transaction submission.
- **Status:** user selects expected fixture phase explicitly. Actual
  canonical recovered image/witness/root and latest receipt checked
  by service; no expected-claim inference from disk and incomplete journal
  refuses. No write. A wrong phase fails closed.
- **Inverse:** only with extra explicit authorization switch, uses same
  exact retained original intent and actual validated plan, inverse
  restores original root/receipt at **new revision 2**. Replay attempted
  after inverse is stale/divergent, not a fresh replay or reset.
- Replay and inverse are exact-image idempotent, no extra WAL frame or
  duplicate state transition on retry. Original signature fixtures are
  historical public data, with supplemented storageMass for fictional
  later transaction contexts; no live consensus source validation.

JSON success output is actual service observed state:
`mode=offline-public-fixture-lab`, `evidenceScope=OfflineClaimOnly`,
`fullAdmission=false`, `networkSupported=false`, `synced=false`,
revision, checkpoint, full UTXO root, latest chain receipt digest,
snapshot digest, actual UTXO record count, exact fixture intent digest,
and complete canonical service `statusHex`. Same state/physical
revision yields identical output regardless of first call/exact retry/
independent reopening. Nonzero exit with diagnostic on refusal or
uncertain outcome; no successful status on failure.

The fixed fixture's authority means only explicit known **offline lab**
claims (never current authenticated network checkpoint). There is no
arbitrary authority provider/flag or root accepted by the command line.
Caller-supplied digest must equal the independently embedded pin and
the actual retained intent must match all pinned bytes exactly. Matching
hashes are local integrity references, not consensus authorization. For
general typed offline intent work, refer to the previous callable service
and its stronger independently supplied authority gates. This executable
does not implement live sync or complete consensus.

## Build and verify

```sh
export TMPDIR=/path/to/disk-backed/workspace-scratch
mkdir -p "$TMPDIR"
python generate.py --check
# Use official pinned Blood 0.0.22 and staged Clang 19 on PATH;
# set BLOOD_CC and LD_LIBRARY_PATH if needed.
./test.sh
```

Runner stages prior actual dependencies from source; validates common
duplicate source equality, only adjusts temporary manifests, runs
`blood check`, VM and native dev/release tests, lint, compiles a native
executable with `blood build kaspa.node_state_cli.main -o <scratch>/blood-state-lab`,
and launches actual independent CLI subprocess smoke from fresh private
temporary directories. The compiled binary path is printed in the build
log; no binary or external installation is needed to modify prior modules.
The script uses prior independently generated service vectors including
complete physical initial/final/inverse images and status outputs; it
compares actual status JSON and all canonical status bytes exactly, checks
actual file preservation, prior fixture pin, single-writer no-follow
guard cases, and rejects live-start/incorrect claim operations. See
VERIFICATION.md for actual measured result and binary provenance.
