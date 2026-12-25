# Coinbase payload, subsidy and reward accounting

Offline native Blood implementation of bounded, public-data portions of Rusty
Kaspa v2.3.0, commit `2607c4629fe3eddad4e957247c6955358fc96e04`.
No transaction construction, node operation, mining, keys, signing, funds,
network communication, or broadcast is implemented. This is a reusable
consensus arithmetic/codec component, not a full block validator.

## Behavior

- `deserialize_payload`: little-endian u64 blue score, u64 subsidy, u16 script
  version, u8 script length, script bytes, and trailing extra bytes. Fixed
  minimum 19 bytes; all four supported pinned profiles have max total 204 and
  max script 150. Failure priority matches Rust: too short, too long, script
  length above max, script truncated. No script execution or version-policy
  validation takes place.
- `serialize_payload` and `modify_payload`: exact raw byte layout; modify
  preserves at most the first sixteen existing bytes as upstream does.
  They intentionally retain the upstream asymmetry: the producer checks
  script length but does not enforce the 204-byte *decoder* limit. A separate
  65,536-byte local resource cap on the produced byte sequence returns None
  beyond that bound. Parse afterward to obtain a consensus-size payload;
  neither encoder nor modifier establishes validity. Modifying short raw
  prefixes preserves upstream truncation semantics and can return an invalid
  payload. No payment or transaction is created by either operation.
- `schedule(network)`, `subsidy_month`, `subsidy_at`, `block_subsidy`:
  preserve all 426 exact published integer monthly values (44000000000 down to
  zero sompi per second), pre-deflationary subsidy, 2,629,800-second months,
  and exact integer-floor elapsed-time calculations on either side of the
  historical Crescendo switch. After dividing each rate-era interval
  independently, the month is truncated and the rate 1/10 subsidy is rounded
  **up**, not down or by floating point. Month indexing clamps at 425 when
  exhausted. Mainnet/TN10 rate activations at 110,165,000/88,657,000 and
  distinct Devnet/Simnet initialization use the preceding verified
  `consensus-params-activation` data, included as byte-identical source copies
  to compile this standalone package (not an altered duplicate).
- `check_payload_context`: checks exact blue-score match and expected subsidy
  from an explicitly supplied header DAA score; error order mirrors
  `check_coinbase_blue_score_and_subsidy`. It is the equality check only.
  Caller establishes header/body authenticity, any genesis treatment, other
  transaction/block validation rules, and context.
- `account_rewards`: takes complete trusted explicitly supplied blue and red
  records carrying source block identities, subsidy, total fees, and
  non-DAA membership. For each blue marked non-DAA, skip both subsidy
  **and fees**. For a DAA-eligible blue, keep a nonzero checked subsidy+fees
  amount, preserving the source blue order. Combine DAA-eligible red
  subsidy+fees, and non-DAA red **fees only**, into the single checked
  `combined_red_reward` (has-red-reward iff nonzero). Return the current
  block's separate scheduled subsidy as well. The result is accounting
  descriptors/amounts, never a spendable transaction or miner payment.
  Bound the total row count to the pinned 248 mergeset limit. Reject malformed
  identities, duplicated block IDs even among excluded rows, or an overflow of
  any evaluated sum instead of using Rust's panic/wrap behavior. Do not
  authenticate membership or subsidies, validate fees, enforce conservation
  against UTXOs, evaluate scripts, infer coinbase maturity, or construct
  destination outputs. Those are distinct consensus layers.

## Test provenance and scope

The fixture generator independently extracts the upstream Rust subsidy table,
month duration, per-network historical activation and deflation constants, raw
genesis payloads, and documented actual mainnet payload. It computes elapsed
time by splitting the rate eras and independently derives the first DAA score
for each monthly boundary, checking before/exact/after, transition, exhaustion,
pre-deflation, and deterministic large-u64 scores. Python `struct.pack/unpack`
gives independent codec expectations, and synthetic public-style reward rows
are independently summed with Python integers.

**164 tests**, including **5,255 distinct network/DAA subsidy fixtures**,
**all 426 immutable integer table entries**, each of the four real genesis
payloads, the source's actual mainnet payload and known serialization fixture,
payload boundary/invalid/truncation tests, contextual mismatch priority,
mixed red/blue accounting, duplicate/overflow/algebraic guards, and exact 248
row maximum. No remote data, live transaction or third-party SDK is used.
`source-receipt.json` records SHA-256 of all five upstream source files and
two identical Blood source dependencies; it is local provenance, not a remote
attestation. The oracle is Python and pinned Rust source, not an executed Rust
test executable.

Run with the already verified Blood 0.0.22 offline compiler and native clang-19
toolchain:

```sh
python3 generate.py --check
blood check
blood lint
blood test --engine vm --timeout 180
blood test --engine native --timeout 180
```

Verification: source/fixture regeneration and byte-identical dependency checks
matched; Blood check passed, lint returned zero findings, **164/164 VM**
and **164/164 native** tests passed (zero failed, skipped, or refused).

## Pinned references

- [CoinbaseManager, codec and published table](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/coinbase.rs)
- [Consensus network params and fork history](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/params.rs)
- [BPS formulas](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/bps.rs)
- [Public genesis fixtures](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/config/genesis.rs)
- [Body payload contextual equality checks](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/pipeline/body_processor/body_validation_in_context.rs)
