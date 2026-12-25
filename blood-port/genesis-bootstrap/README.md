# Immutable configured genesis bootstrap witness (offline)

Pinned Rusty Kaspa v2.3.0 (commit
`2607c4629fe3eddad4e957247c6955358fc96e04`) and native Blood 0.0.22. This
package derives the **exact known genesis identity and fresh local state seed**
for each official configured network. It does not create arbitrary blocks,
mine, authorize any transaction, operate a node, synchronize, import a pruning
proof, create a spendable output, or process real funds.

## API

- `bootstrap(network)` constructs the official immutable configured genesis
  fixture using the preceding verified parameter/genesis data.
- `verify_fixture(network, header_preimage, body_fixture)` accepts only the
  exact configured byte sequences and then uses the actual existing
  canonical header/hash parser and protobuf body decoder. Recomputed header
  hash, singleton full transaction hash/Merkle root and genesis transaction
  ID must match the official genesis data/structure. The one fixed v0
  coinbase fixture has zero inputs, outputs, mass, gas and lock time,
  with exact reserved coinbase subnet and public checked-in genesis payload.
  This is not a general encoder for transactions, nor a permissive protobuf
  normalizer: semantically equivalent but differently encoded fixture bytes
  are deliberately outside the exact fixture-only API.
- `Bootstrap` fields are private; `metadata`, `header_preimage` and
  `body_fixture` return independent copies. No caller-provided genesis
  override, hash, UTXO rows or arbitrary seed metadata can create a sealed
  bootstrap witness. Each of the four official profiles has exact
  provenance checks.
- `verified_initial_utxo(seed)` exposes an independently computed empty
  committed-state copy **only if** the header's UTXO commitment equals the
  actual empty MuHash. It returns None for the mainnet checkpoint. The
  local fresh seed metadata still records the exact empty accumulator
  (384 little-endian bytes representing 1) and finalized commitment
  without falsely making that state available as trusted mainnet state.

## Crucial genesis and virtual-state distinctions

The source's `GenesisBlock::build_genesis_transactions` creates the exact
single coinbase with no outputs. Its parsed payload contains nominal subsidy
100,000,000 sompi, but genesis receives **no reward**. This value does not
match ordinary subsidy at genesis DAA score; genesis is written by
`process_genesis` directly and is not validated as an ordinary coinbase,
ordinary DAA block, active-chain PoW sample or spend. The configured public
identifiers are verified, not mined.

The pinned mainnet genesis is a historical checkpoint at DAA 1,312,860. Its
header UTXO commitment is
`710f27df423e63aa6cdb72b89ea5a06cffa399d66f167704455b5af59def8e20`.
The fresh local seed the pinned processor initializes is EMPTY_MUHASH,
`544eb3142c000f0ad2c76ac41f4222abbababed830eeafee4b6dc56b52d5cac0`.
These are **not equal**. Hence the sealed result specifically says
`CheckpointHeaderOnlyNeedsImport` and **will not expose an authenticated
empty mainnet UTXO set**. Actual state requires the separate validated
checkpoint/pruning data import path; this module does not reconstruct or
invent the missing historical set. Testnet10, Devnet, and Simnet's configured
genesis header commitments do match the computed empty state and return
`VerifiedEmptyGenesis`.

Other exact pinned initial metadata:

- Canonical genesis header has **no parents**, header blue score/work zero,
  accepted root zero, pruning-point field zero. The local **stored** genesis
  relation/selected-parent is the special ORIGIN (32 bytes of 0xfe), not a
  fabricated parent in the header bytes.
- Local genesis acceptance data, UTXO diff, and pruning sample are empty/
  zero as the pinned `commit_utxo_state` initialization specifies. No
  storage is written here. Selected chain starts at index zero with genesis;
  initial pruning point, retention checkpoint, retention-period root and
  UTXO-set position are genesis.
- The virtual state selects genesis, contains exactly one blue (genesis),
  no reds, blue score **1**, and exact cumulative work
  `calc_work(genesis.bits)` from the previous work module (genesis header
  work itself remains zero). Virtual DAA score, bits and PMT are the
  configured genesis score, bits and timestamp. No virtual reward; non-DAA
  contains genesis; local UTXO diff and multiset seed are empty.
- Exact specialized `compute_genesis_seq_commit` virtual seed: one v0
  activity leaf of the known transaction ID/ordinal zero, one coinbase lane,
  zero parent sequence commit, fixed context using virtual blue score 1,
  miner payload leaf using the genesis hash and encoded zero blue-work
  length. The one nonzero active-lane leaf on an empty SMT becomes the
  **collapsed singleton root** (domain-separated hash of lane key and active
  leaf), not an uncompressed 256-level folding. The already verified
  sequence-commit primitive hashes are reused; the additional three fixed
  domain-separated hashes use Blood's native public BLAKE3 API.
  Then the activity/payload-context/state/sequence roots match the pinned
  computation. Genesis header accepted-root field nevertheless remains zero;
  this is a **fresh virtual seed**, not the historical header's accepted
  root. As the pinned source comments note, historical/pre-Toccata genesis
  state is replaced when syncing via pruning-point proof. No general SMT
  update/import, live sequencing proof, or metadata store is supplied here.

## Independent verification and public corroboration

`generate.py` independently parses the actual bundled Rust genesis data,
recomputes header and full transaction/ID digests via standard-library keyed
BLAKE2b, constructs the exact fixed public protobuf payload fixture,
computes the normalized empty MuHash from the public arithmetic identity,
derives exact 192-bit work using independent Python integer compact-target
division, and independently computes all eleven singleton sequence-state
intermediate/final hashes via the previous independent one-chunk Python
BLAKE3 reference. It cross-checks the pinned upstream coinbase lane-key
constant and the prior protoc-generated public TN10 genesis transaction.
No upstream Rust executable, live network or PoW search is used.

Additionally, the derived Devnet virtual sequence seed
`842b7647a9583f793a618deb97f25cb0807fcecf6f8454ab38bbda7141145684`
**exactly matches** the stored accepted-ID Merkle root field in the first
child of the same configured Devnet genesis across all three bundled public
Go-origin `goref` corpora, as recorded in `source-receipt.json`. These archive
corpora use custom blockrate config; this is evidence for the genesis seed
value, not independent proof of acceptance or a claim of default-network
sync.

29 tests: four official fixture/header/transaction hashes and all 45 metadata
fields, four independent exact sequence-state seeds, four local empty-state
or checkpoint-only cases, immutable fixture mutation/truncation/control
checks for each network, all 12 ordered cross-network mismatches including
mixed header/body, and the three-archive Devnet seed corroboration. Source
receipt contains the exact public byte fixtures, hashes, verified initial
work and seeds, source SHA-256, and archive provenance. Staging harness
copies previous sibling source files byte-for-byte. Its temporary
sequence-commit manifest's root-only toolchain pin is relocated to the new
workspace root, without changing original manifest or any code.

Run with the verified configured Blood 0.0.22 offline compiler and native
clang-19 toolchain, under workspace TMPDIR:

```sh
python3 generate.py --check
python3 run_tests.py /path/to/blood vm
python3 run_tests.py /path/to/blood native
```

Check/lint clean; exact fixture/source receipt regeneration passed;
**29/29 VM and 29/29 native tests passed** (zero failed, skipped, refused).
See `verification.log` for source dependency digests and results.

## Pinned references

- [Genesis fixtures](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/genesis.rs)
- [Header genesis initialization](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/header_processor/processor.rs)
- [Virtual genesis processing and seq_commit seed](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/virtual_processor/processor.rs)
- [VirtualState::from_genesis](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/model/stores/virtual_state.rs)
- [GHOSTDAG genesis and virtual score/work](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/ghostdag/protocol.rs)
- [Sequence hash primitives](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/seq-commit/src/hashing.rs)
- [SMT collapsed singleton root](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/crypto/smt/src/tree.rs)
- [EMPTY_MUHASH](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/crypto/muhash/src/lib.rs)
