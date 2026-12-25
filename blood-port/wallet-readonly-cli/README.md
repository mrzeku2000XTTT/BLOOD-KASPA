# Native Blood wallet read-only CLI

Pinned Rusty Kaspa v2.3.0, Blood 0.0.22. This is an actual native executable
using existing sealed Blood node startup and historical archive state
libraries. It does not implement custody, signing, private-key generation,
wallet file import, transaction sending/broadcast, live RPC, network
connection, mining, or mainnet balance. No current UTXO authority has been
manufactured.

## Commands

The executable reads existing local verified fixture files and emits JSON.
The node prefix is compatible with the existing separate
blood-tn10-node --offline-node lifecycle commands. The archive prefix is
compatible with the existing archive-indexed-persistent-state active
manifest/checksummed shard store; only exact historical rows 4996 and 5000
are supported. It does not initialize either store or mutate them.
Use private, known fixture directories, not a production Kaspa data directory.
A valid opaque historical snapshot is still historical, not active TN10.

    blood-wallet-readonly --help
    blood-wallet-readonly address testnet-10 <public-testnet-address>
    blood-wallet-readonly node-status <existing-private-tn10-prefix>
    blood-wallet-readonly node-balance <existing-private-tn10-prefix> <public-testnet-address>
    blood-wallet-readonly archive-balance <existing-public-archive-prefix> 4996 <public-devnet-address>
    blood-wallet-readonly archive-balance <existing-public-archive-prefix> 5000 <public-devnet-address> [more watches]

'address' supports mainnet, testnet-10, testnet-12, simnet and devnet
prefix validation, exact public script shape and canonical address.
No address key derivation or inferred ownership.

'node-status' calls the actual startup read_only gate, then the
tn10-native-node opaque Snapshot binder, reporting exact lifecycle seal,
genesis identity/root, local genesis checkpoint verification, and any
original durable partial evidence generation, target and route count.
This is local checkpoint status, not a live P2P node state.

'node-balance' validates the supplied address and obtains the same sealed
status; returns machine-readable availability UnavailableUnsynced,
balance:null, liveBalanceAvailable:false and exit 3. It deliberately does
not interpret a verified empty local genesis as a current zero balance.
No positive current balance is possible before actual authenticated
current accepted state exists. Invalid argument/corrupt/missing state
returns nonzero without any balance report.

'archive-balance' reconstructs the original pinned archive witnesses from
existing independently retained public Go-origin fixtures, reopens actual
persisted active marker/shards, checks exact complete original root and
block identity, restores the typed index from the actual disk state,
rebinds the restored state using the independent full-root check, then
uses the read-only SDK context on the supplied public watch scripts.
The result includes active generation digest/sequence root/revision,
actual complete rooted UTXO count, SDK Devnet display maturity totals
and per-watch results. Decimal sompi amounts are JSON strings to avoid
precision loss in JavaScript. Stasis has a separate diagnostic subtotal
and is excluded from mature/pending; no wallet ownership, live balance or
current admission is implied. At most 16 unique watch addresses per CLI
call. Unexpected archive row, malformed/duplicate/cross-network watch,
missing or corrupt on-disk state fails closed.

## Reproduce (fresh clone)

From repo root, run
    python3 blood-port/cli-replay/fetch_public_corpus.py
to restore allowlisted original reference source; source-only repo does
not vendor raw Rust reference files. Use pinned Blood 0.0.22, verified
LLVM/Clang19 toolchain on PATH and a disk-backed TMPDIR. The runner invokes
the existing verified TN10 native-node staging in an isolated directory;
reuses original public source/checksum fixtures, stages existing
native-node query binder as a *library* without its mutating CLI,
then builds our read-only executable. No older files are changed.
For a retained local verification binary:

    KEEP_WALLET_WORKSPACE=1 ./test.sh

The runner prints the executable path; it separately builds the existing
native node executable for controlled smoke setup and a test-only archive
store writer. The writer source is not included in the production wallet
executable. All test state is newly created scratch public fixture state,
no actual accounts or funds. The test verifies native subprocess JSON,
file hash immutability on read-only success and failure, and external
opaque-token privacy compile failures. The independently generated
fixture-manifest.json includes exact original archive roots/DAA and
balances, SDK references and captured local node lifecycle markers.
