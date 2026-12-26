# Archive-bound ChainblockSeqCommit script context

Blood-native implementation of previously unsupported opcode `0xd4` in an
isolated, pinned overlay of the general script engine. Reference: Rusty Kaspa
v2.3.0, commit
[2607c4629fe3eddad4e957247c6955358fc96e04](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04).
No changes to the preceding general-script-execution, signature verification,
or header authority sources.

## What is proven

* `kaspa.archive_seq_accessor.open_original` reuses opaque
  `kaspa.archive_pruning.Authority` for the exact 32 or 1200 canonical original
  public Custom450 headers, including recomputed header identities and selected
  topology. The parsed header's **declared** accepted-id/sequence field is saved
  from the same checked preimage. A child row fixes the actual selected parent,
  selected blue score, and visible earlier header roster; caller cannot set a
  fake commitment, selected-parent score, or finality depth.
* `for_child` produces an opaque archival accessor. `lookup` checks the
  original order: exact 32-byte hash, known reachability, selected-chain
  membership, then `low.saturating_add(finality_depth) > high`. Depth is 200
  for this original archive profile. A missing hash produces the corresponding
  upstream BlockAlreadyPruned *error class*, meaning outside/missing from our
  bounded retained roster, **not** evidence the block was physically pruned.
* The script overlay adds `diagnose_archive_input` using that accessor in the
  existing bounded contextual VM, with regular stack/conditional/P2SH handling,
  original public signature verification and committed budget metering. An
  active opcode with no accessor fails before popping. An inactive branch skips
  it, just like the original engine. Successful push costs exactly 32 new stack
  bytes. Independent public source program controls check clean-stack/EQUAL,
  P2SH (70 units including four hash-input cost units), and the fourth
  32-byte push crossing the 9999 free budget (10028 used, succeeds at 19999).
* Actual archive examples: child 31 selected parent 27 and ancestor row20,
  known non-selected row30, row31 not in predecessor roster. The independently
  located actual depth199/200/201 cases are child205/209/214 with rows0/6/11.
  Depth199 succeeds; 200 and 201 reject. Known nonselected row1 rejects before
  depth at child214. Wrong expected root, unknown/malformed hashes, absent
  accessor and stack errors also covered. Prior genuine public upstream v0
  Schnorr regression remains valid and uses 100001 script units.
* Independent Python recomputes all 1200 original preimage hashes and selected
  parent from original parent lists/work/hash. Actual Rust 1.85.1 compiles exact
  pinned opcode and accessor method bodies, exact StackEntry Hash conversion,
  pop/push methods, original conditional execution/meter branch, original
  RuntimeResourceMeter and ScriptUnits arithmetic. Standalone storage/VM shell
  uses only public source-derived query contexts. 31 exact Rust/Python checks:
  20 opcode cases, 8 depth/saturation controls, original upstream mock script
  vector, and two budget gates. The full upstream Rust transaction VM is not
  built by this small differential; upstream mock case is Rust-only, since
  Blood only accepts the genuine pinned archive authority, not an arbitrary mock.
* Pinned Blood 0.0.22: VM 7/7 (32-row scope), native release 8/8 (adds the
  actual 1200-row strict depth boundary), check passes; lint shows one inherited
  nonblocking multisig manual-for-else advice. 5/5 deliberate cross-package
  private field, forged accessor, private interpreter helper and namespace-spoof
  attempts denied by the compiler.

## Boundary

The original archive is skip-PoW and retained header-only for this module.
The commitment is the hash-authenticated **declared header field**; this does
not establish actual body sequence/UTXO acceptance, authentic current chain
status, present-day reachability, physical pruning, activation, or spending
authority. `Review` explicitly reports `archive_only=true`,
`declared_header_commitments_only=true`, `current_authority=false`. Selected
parent DAA is informational (not assertion of caller transaction POV). The
script's supplied UTXO/activation context remains caller-provided diagnostic
data; even valid synthetic scripts cannot authorize real transactions. The
existing VM's other subset limits remain unchanged, including ZK/unknown
opcodes and unsupported contexts. No private keys, signing, network, live
admission or production writes.

## Reproduce offline

Fetch the exact public corpus from repository root first:
`python3 blood-port/cli-replay/fetch_public_corpus.py`. This includes the
original archive and the pinned Rust files in `rust-receipt.json` if rerunning
the Rust differential. Use Blood 0.0.22 with the verified local Clang/LLD 19
toolchain in PATH and BLOOD_CC. Run `bash blood-port/chain-seq-script-context/test.sh`.
Enable independent Rust compilation with RUSTC pointing to rustc 1.85.1 and
`RERUN_RUST=1`. The tests run in fresh isolated workspaces with no network;
`stage.py` assembles the exact prior sources and the inspectable overlay.
The persisted 1200-header test fixture is materialized from the existing
`archive-pruning-finality-authority/checkpoints` pinned compressed source.
`STAGED-SHA256.txt` pins all 36 native stage source files (VM intentionally
omits the full fixture and its test); `SOURCE-SHA256.txt` pins this source-only
module. `source-receipt.json` and `rust-receipt.json` preserve exact controls
and expected/observed results. No binary or private capture is shipped.
