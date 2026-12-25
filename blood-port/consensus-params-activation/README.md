# Consensus parameters and activation helpers (offline)

This package provides one reusable, native Blood reference for the pinned default
network parameters of Rusty Kaspa **v2.3.0** at commit
`2607c4629fe3eddad4e957247c6955358fc96e04`. It does not connect to any network,
create blocks, mine, operate a wallet, or independently validate consensus.

## API and scope

- `parameters(Network.Mainnet | Testnet10 | Devnet | Simnet)` gives the
  published fixed consensus table, including each genesis identity, version,
  Merkle root, UTXO commitment, timestamp, bits, fixed public nonce, DAA score,
  and coinbase payload. Digests retain raw byte order; the maximum numeric
  target has an explicit unsigned big-endian encoding.
- `network_from_name` accepts only the four exact prefixed byte names
  (`kaspa-mainnet`, `kaspa-testnet-10`, `kaspa-devnet`, `kaspa-simnet`).
  For this deliberately strict selector, unsupported suffixes, extraneous
  suffixes, other case spellings and unprefixed names return None. It is not a
  port of the permissive network-name parser or its error types.
- All four fixed profiles use 10 BPS current settings. Mainnet and TN10 have
  distinct historical 1-to-10 BPS Crescendo thresholds, 110,165,000 and
  88,657,000 DAA score. Devnet and Simnet use always-active 10 BPS history.
  The current blockrate, sample intervals, size bounds, depths, maturity,
  mass/lane limits, version and common transaction-related constants match the
  pinned Rust fields. Only Simnet's pinned default sets `skip_proof_of_work`.
  That field is descriptive; this package does not execute any PoW rule.
- `bps_history` is the explicit historical forked rate, separate from
  `bps` and the current window/limit getters. All four profiles' current
  DAA block-window span is 26,440; PMT size is 27, rate 100; DAA size is
  661, rate 40, minimum 150; expected DAA window duration is 2,644,000 ms.
  It does not parameterize or claim validation of archived pre-Crescendo
  blocks. The retained source represents Toccata's versions/limits as current
  fields; it has no separate configurable Toccata activation score. Do not
  fabricate or infer one.
- `ForkActivation`'s inclusive comparison preserves the exact upstream
  behavior, including **NEVER = u64::MAX** evaluating active at that exact
  maximum score. Delay and early shifts are saturating except the ALWAYS and
  NEVER sentinels remain unchanged. `ForkedU64` exposes get/before/after,
  raw post, delay, and ordered bounds; the sentinels preserve upstream
  before/after/bound distinctions even at u64::MAX.
- Activation range helpers reproduce the upstream strict endpoint and
  short-circuit order for nonoverflowing sums. For an overflowing sum that
  would be evaluated in Rust, they explicitly return None / Overflow instead
  of choosing its debug panic or release wrap. The always/never handling
  is otherwise unchanged.
- `block_mass_cofactors`, `finality_duration_ms`, `difficulty_window_block_units`,
  `expected_difficulty_window_duration_ms`, and `anticone_finalization_depth`
  are intended for records returned by `parameters`, not caller-modified or
  untrusted configurations. This package does not authenticate parameters,
  support arbitrary BPS tuning, implement override/serde, DNS seeders,
  networking/ports, or revalidate full genesis headers/transactions.
- This source-only package is an importable building block for replacing
  scattered literals in later integration. It does not change any previous
  validation module or prove the integrated node.

## Independent source parity

`generate.py` parses the bundled Rust source, not the Blood implementation.
It strips Rust comments, extracts numeric constants and struct fields, reads
the GHOSTDAG K table, reconstructs the little-limb maximum target as 32 BE
bytes, extracts raw genesis digests/payload arrays and the EMPTY_MUHASH
reference. Its constrained arithmetic AST evaluator never executes Rust or
external expressions. Python independently computes integer rate/depth
formulas, limits/cofactors and activation boundary expectations. The generated
`params_tests.blood` comprises **109 tests**, with **857 assert statements**
(including failure branches), and 96 range-helper cases. The four tables each
assert 38 parameter/derived-blockrate and mass/lane fields, nine genesis fields,
eight derived numeric values/cofactors, and rate history around activation.
`source-receipt.json` records SHA-256 of the eight bundled upstream source
files. It is a local provenance receipt, not a new remote attestation.

Run from this package with the verified offline Blood 0.0.22 compiler and
native clang-19 toolchain already configured:

```sh
python3 generate.py --check
blood check
blood lint
blood test --engine vm --timeout 180
blood test --engine native --timeout 180
```

Verification: both independent fixture and source receipt regeneration checks
matched exactly. Compiler check passed; lint returned zero findings;
**109/109 VM** and **109/109 native** tests passed (zero failed, skipped, or
refused). No upstream Rust test executable was run; the parity oracle is
source extraction plus independent Python arithmetic.

## Pinned references

- [Params, BlockrateParams, ForkActivation and ForkedParam](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/params.rs)
- [Consensus constants](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/constants.rs)
- [BPS formulas and GHOSTDAG K](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/bps.rs)
- [Genesis definitions](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/genesis.rs)
- [Shared consensus constants](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/constants.rs)
- [Network IDs](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/network.rs)
- [BlockMassLimits and MassCofactors](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/mass/mod.rs)
- [EMPTY_MUHASH](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/crypto/muhash/src/lib.rs)
