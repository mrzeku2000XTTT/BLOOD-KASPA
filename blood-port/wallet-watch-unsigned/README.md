# Blood watch-address manager and bounded unsigned wallet planning

This package implements the next wallet-source slice in Blood 0.0.22. It is an offline watch-only address manager and single-transaction draft planner, not a signer, spendable wallet, current-node transaction builder, or broadcaster. All executable inputs in verification are public original Kaspa archive fixtures and pinned public address examples. The user-uploaded personal checkpoint is neither needed nor used.

## Native surfaces

- `Watch` is an immutable, sealed, single-network set of at most 64 canonical public addresses. Add/remove/list validates the pinned address/script round trip, rejects duplicate/cross-prefix data, and returns a new deterministic portable token. Its binary form is `KBWATCH1`, network byte, count byte, length-delimited ASCII addresses sorted lexicographically, then SHA256. Canonical lowercase hex is the text representation. The checksum detects corruption; it proves no ownership or authenticity. No wallet-file write, account derivation, seed or secret storage is implemented.
- `candidates` takes an opaque original archive `Bound` and matching authenticated complete `FullState`. It matches exact watched version-zero scripts and current SDK display maturity, then requires archived consensus maturity (200 DAA for coinbase), ordinary maturity, no covenant, supported Schnorr P2PK inputs and checked values. `Eligible` and `Plan` are sealed; callers cannot forge state authority or selected amounts.
- `select_unsigned` accepts explicit integer sompi recipient amount, fee, fee ceiling, watched change address, deterministic `SmallestFirst` (SDK default direction) or opt-in `LargestFirst` order, max 128 inputs at API level, and optional exact authenticated priority outpoints. Equal values use hash/index as explicit deterministic tie-breaker; this is a Blood ordering choice, not an SDK stability guarantee. Priority inputs are validated and deduplicated and never accepted with caller-supplied values. An unsigned draft uses the first feasible prefix, or fails rather than guessing. CLI argument count is separately bounded (up to 69 priority keys); candidates and selection API are bounded by the authenticated archive.
- A separate estimate computes size and mass at pinned SDK minimum-one-signature assumption without adding a fake signature to the transaction: 66 extra serialized bytes/input, exact compute and transient arithmetic, SDK minimum-relay heuristic at 100 sompi/mass, and conservative output/change dust floors. Historical storage mass (parameter 10,000) is used for the actual archived v0 draft; the SDK current 10^12 calculation is a separately labeled diagnostic. The planner checks fee cap, limits, and conservation, refuses dust donation/increased fees, and independently re-proves exact selected UTXOs and reviews economics and historical maturity/sequence/mass via the existing sealed RPC admission boundary. Published output contains unsigned canonical bytes, transaction ID/full hash, unsigned RPC transaction projection and exact selected public UTXOs; signatures, ownership and live admission are all false.
- `current-plan` reads the real unified native TN10 startup state using the existing sealed node and wallet status interfaces. Genesis-only or partial captured state returns `UnavailableUnsynced`, nested `balance:null`, `draft:null`, `liveAdmissionAllowed:false`, exit 3. Missing/corrupt state refuses with exit 2. It never estimates spendable current balance from captured public blocks.

## Commands (native executable)

```
watch-create <mainnet|testnet-10|testnet-12|simnet|devnet> [address ...]
watch-add <token> <address>
watch-remove <token> <address>
watch-show <token>
archive-plan <existing-prefix> <4996|5000> <watch-token> <recipient> <watched-change> <amount-sompi> <fee-sompi> <fee-ceiling-sompi> <smallest|largest> <max-inputs> [txid:index ...]
current-plan <existing-tn10-prefix> <testnet-10-watch-token>
```

The archive command only opens already provisioned, exact public Custom archive disk witnesses and independently rebinds the original state root. The test runner's separate archival fixture provisioner is not linked as a write operation to the planner. Displayed amounts are decimal strings in JSON for lossless transport. Tokens expose their public addresses: treat them as a portable list, not a credential. No `sign`, broadcast, or submission commands exist.

## Reproduce

From the port root, with the verified Blood 0.0.22 toolchain and native LLVM 19 environment on PATH:

```sh
python3 blood-port/cli-replay/fetch_public_corpus.py
python3 blood-port/historical-indexed-state-replay/materialize.py
python3 blood-port/wallet-watch-unsigned/generate.py --check
# Use a sufficiently large private disk-backed scratch TMPDIR if /tmp is small.
bash blood-port/wallet-watch-unsigned/test.sh
```

`generate.py` pins exact official Rust v2.3.0 source hashes and independent source values in `fixture-manifest.json`; it reuses the existing compressed archive and public SDK fixture source generators to materialize the private staged witness and helper code. No large generated Blood witness source or upstream Rust source is redistributed here. The smoke script provisions only public archival test fixture state in disposable scratch, invokes the native planner in its own child processes, checks original hashes/bytes independently and compares every read-only file before/after. See `VERIFICATION.md` for executed results and what remains unverified.

## Source references and limits

The reference is [rusty-kaspa v2.3.0](https://github.com/kaspanet/rusty-kaspa/tree/v2.3.0), in particular [UTXO iterator](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/wallet/core/src/utxo/iterator.rs), [UTXO context](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/wallet/core/src/utxo/context.rs), [generator](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/wallet/core/src/tx/generator/generator.rs), [generator tests](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/wallet/core/src/tx/generator/test.rs), [mass](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/wallet/core/src/tx/mass.rs), and [consensus mass](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/core/src/mass/mod.rs). Exact file SHA256 is committed in the manifest. The independent Python calculations and Blood native comparisons establish the listed formulas and public archived drafts; the whole Rust SDK wallet generator was **not executed** for these custom archived plans. They are not claimed bit-identical full SDK generator outputs.

Remaining unimplemented scope includes compound/recursive generator staging, generator stash and multiplexer semantics, chained unconfirmed input creation, fee-rate quote and live policy, complete arbitrary scripts/covenants, cryptographic wallet key custody/derivation, signing, broadcasting, current authenticated sync and spendable balances. Archive fixture authority cannot cross into current TN10. This package is not live-wallet software: do not treat its historical example values as assets owned, a current balance, or valid spend authorization.
