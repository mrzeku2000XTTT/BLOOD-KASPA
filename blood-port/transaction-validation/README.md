# v0.9 transaction isolation and non-contextual mass

Actual Blood implementation of the pinned Rusty Kaspa 2.3.0 **isolation**
transaction-validation rules and non-contextual compute/transient mass.
Experimental, offline, public synthetic fixtures only. This is consensus
rule code, not another unsigned transaction builder. No live UTXO,
signature, wallet, private data, or network use.

## Reference

- [Transaction isolation validation](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/src/processes/transaction_validator/tx_validation_in_isolation.rs)
- [Transaction types and ComputeCommit](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/core/src/tx.rs)
- [Subnetwork formats](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/core/src/subnets.rs)
- [Mass calculation](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/core/src/mass/mod.rs), [mass units](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/core/src/mass/units.rs)
- [Consensus limits](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/core/src/config/params.rs), [BPS parameters](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/core/src/config/bps.rs), [constants](https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/consensus/core/src/constants.rs)

All port rules were read from these source files in the supplied pinned
archive. The archived Rust test runner itself was not built or executed here.

## Public API

- `Tx` carries full version, input/output arrays, fixed-width 32-byte
  outpoint IDs and 20-byte subnetwork IDs, signature-script and SPK bytes,
  sequences, lock time, gas, payload, and storage mass commitment. The input
  compute commitment uses distinct tagged `Sigops(u8)` and `Budget(u16)`
  values, including actual presence of a zero-valued tag; output covenant
  binding has explicit Option presence and its own fields.
- `default_limits()` matches current pinned mainnet/TN10 ten-BPS limits:
  1,000 inputs/outputs, maximum signature-script 250,000 bytes, SPK 10,000,
  coinbase script 150, GHOSTDAG K 124. `Limits` permits explicitly different
  trusted test parameters. No network-specific mutable settings lookup.
- `validate(tx, limits)` returns a typed first isolation rule failure or
  success. Mirrors order: input count and signature size, output count and
  script size, coinbase restrictions, output value ranges and aggregate,
  duplicates, gas, subnetwork ID shape, version, commit/covenant tags.
  Native/coinbase IDs are reserved, malformed system/lane IDs rejected;
  version 1 lane shape and gas conditions are recognized in isolation,
  without claiming that header activation permits them.
- `noncontextual_masses(tx, limits, byte_factor, script_factor)` validates
  isolation first and returns estimated size, compute mass and transient
  mass. Use byte factor 1 and script factor 10 for pinned mainnet/TN10.
  Exact Rust deterministic estimated-size components (including the
  32-byte payload-hash accounting overhead, v1 budget and covenant bytes)
  are kept separate from actual wire serialization. Output script version
  contributes 2 bytes to script mass; v0 sigops cost 1000 per unit, v1
  compute budget costs 100; transient = 4 × estimated size. Coinbase compute
  and transient masses are 0. Input bytes provided determine size; this
  cannot estimate future signing bytes or certify actual signatures.

The two distinct gas reason variants represent upstream TxHasGas diagnostic
reasons. The source's TooManyOutputs diagnostic supplies max_tx_inputs as its
second argument, even though rejection checks max_tx_outputs; this behavior
is retained and tested. SubnetworksDisabled omits only source error-display
payload; the caller holds the transaction's subnet. The added MassOverflow
represents checked rejection for unrepresentable estimates or factors rather
than overflowing. The input duplicate scan is pairwise, bounded under
network limits; it is deliberately not a performance-equivalent copy of
Rust's hash set. Treat large custom Limits as trusted configuration, not
peer-supplied parameters. This package operates on its own typed transaction
model; adapting existing codec/RPC types is later integration work.

## Evidence

25 direct tests include exact first-error precedence, duplicates (including
nonadjacent duplicates), per-item and aggregate value bounds, script/count
limits, ordinary versus coinbase limits, 254 invalid reserved subnet first
bytes across v0/v1, user-lane tail validation, zero-valued incorrect tags,
covenant binding presence, mass arithmetic/overflow, and a shape-only
projection of the pinned Rust isolation fixture with synthetic bytes.
32 more independently generated mass fixture tests vary transaction version,
script lengths, commitment units, output count, payload, covenant presence,
coinbase and arithmetic factors, using Python standard-library exact integer
arithmetic. Run `python3 generate_mass_vectors.py` in this directory and
compare the regenerated checked-in file; SHA-256 is
`639ebbd768301291d10504df013377d6759b541d69b16d37108c1422f1fdaf53`.
The generated data is independent arithmetic reference evidence, not a
current cross-implementation Rust execution.

Run with the pinned compiler (0.0.22) in PATH:

```sh
./test.sh
./test.sh --native   # also requires Clang 16+; tested with staged Clang 19.1.7
```

The test script stages the package in a fresh temporary directory, disables
automatic fetching and verdict-cache reuse, runs VM/check/lint, optionally
native. Final isolated run: **57/57 VM and 57/57 native**, both without
skips/refusals/failures, plus successful check and 0 lint findings.

## Not implemented or claimed

Isolation acceptance is deliberately not whole transaction validity:
some structures (empty outputs, arbitrary script version, arbitrary
covenant authorizing index at v1) pass these checks because the matching
validation happens elsewhere. Header/DAA fork activation, relative or
absolute sequence locks, script evaluation/signature checking, covenant
authorization, UTXO lookup, spend maturity, value conservation/fees,
storage commitment correctness, total block mass and block/lane gas rules,
mempool policy, and node/network admission are outside this package.
No signing, RPC submission, wallet or independent-node parity claims.
