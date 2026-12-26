# KIP-21 user-lane contextual script diagnostics

Source-only Blood 0.0.22 module for the pinned original
[Rusty Kaspa v2.3.0 2607c4629fe3eddad4e957247c6955358fc96e04](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04).
The previous native-spend contextual VM deliberately refused every non-native
subnetwork/gas. The pinned isolation implementation permits v1 user lanes
and gas, so that narrow extra restriction prevented valid lane script
diagnostics. This stage adds the supported context without relaxing the old
native-only API or granting any current authority.

## What changes

* `kaspa.covenant.check_lane_context` and `lane_covenant_step` are added to
  the prior exact covenant source in an isolated stage. They first run the
  original isolation predicates, then insist on v1 user-lane shape: 4-byte
  namespace + 16 zero bytes, with bytes 1..3 not all zero (the 19-zero-tail
  case is reserved native/coinbase/system). A caller cannot set arbitrary
  network shape or circumvent isolation. Previous native `check_context`
  and `covenant_step` remain native-only. The new VM overlay dispatches
  covenant steps through the correct checked context, avoiding a second
  native-only refusal inside previously existing opcode execution.
* `kaspa.user_lane_script.review_lane` reuses actual contextual UTXO,
  fee/storage, noncontextual compute/transient mass, covenant grouping,
  script budget/static estimates and actual pure Blood VM with real
  introspection: TXSUBNETID(0xb6), TXGAS(0xb7),
  TXPAYLOADSUBSTR(0xb8), TXPAYLOADLEN(0xc4). Valid user-lane continuation
  covenant and its authorizing output count execute; incorrect genesis ID
  and storage mass errors remain rejected before script. Exact original
  signed-magnitude gas casts include high gas values as **context-only**
  controls; none infer admissibility of a block containing such a gas value.
* `lane_digest` independently checks contextual lane rules and returns only
  the existing real v1 Schnorr signing hash (no signing). 30 independent
  keyed BLAKE2b preimage controls cover all six supported modes, distinct
  namespace/gas/payload mutations, non-native empty payload hash (not
  native-zero sentinel), and actual covenant binding. No fabricated signed
  v1 lane positive or signature-generation operation.
* The prior deprecated ZK verifier remains explicitly unavailable for lane
  scripts and the original static Op16 panic is a typed review refusal.
  The real prior chain-sequence accessor works with an actual 32-header
  pinned public archive declared-header field; its absence fails closed.
  No broad archive replay duplicated. The prior two original public native
  TXSUBNETID/TXGAS script-test vectors and genuine original public signed
  v0 Schnorr regression continue to work in the old native path.

## Evidence and limits

Compiled standalone original Rust reference (rustc 1.85.1) executes exact
`check_gas`, `check_transaction_subnetwork`, `check_transaction_version`,
four original opcode bodies, their numeric serialization/deserialization,
substring/index and stack push/pop methods on a small typed transaction and
stack adapter (not a full Rust node/VM). Exact 43 checks:
20 shape/version/gas controls, 12 gas stack representations and 11
subnet/payload/range/invalid-source controls. Independent Python produces
30 v1 digest controls from the pinned original preimage formula; all Blood
hashes match exactly. The actual source's native script fixtures are pinned
and executed; binary source oracle is not a real signed user-lane spend.

Blood VM 10/10 and native release 10/10, check passes; lint one inherited
nonblocking multisig loop advice. Four of four compiler privacy probes deny
private lane scope/step and raw VM bypass including same-namespace spoof.

Caller UTXO and activation remain unauthenticated, and review values explicitly
say root_authenticated=false, block_lane_occupancy_verified=false,
current_authority=false. Lane count, gas accumulation/per-block caps,
network activation, complete source UTXO acceptance and physical state
transitions are NOT established here. Those are distinct from the original
contextual transaction script checks. No native application of a block,
production changes, private keys, signing, transaction submission or funds.

## Reproduce

Fetch exact publicly pinned original source via
`python3 blood-port/cli-replay/fetch_public_corpus.py` from repo root.
With Blood 0.0.22, verified Clang/LLD19 and optional RUSTC for the local
original-source differential:
`bash blood-port/user-lane-script-context/test.sh`.
Enable `RERUN_RUST=1` for direct original Rust execution.
The stage assembles the exact preceding budget/covenant/VM source and verifies
the input overlay hashes. Source-only receipts and source stage (46 files)
are SHA256-pinned, no binaries or private data included.
