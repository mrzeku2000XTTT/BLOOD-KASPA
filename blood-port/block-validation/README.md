# Bounded isolated header validation (v0.10)

This module composes the existing canonical header parser and public, single-header proof-of-work verifier. The actual Blood routine validates the exact ordinary Rusty Kaspa v2.3.0 non-genesis header isolation checks for supported inputs; it does not admit blocks to a chain or prove state compatibility.

## Entry points

- `kaspa.block_validation.validate_preimage(data, claimed, limits)` parses the canonical **header hash preimage**, not a network message, checks its known public identifier, and validates it.
- `validate_claimed_header(header, claimed, limits)` does the same from the typed header representation.
- `tn10_limits(now_ms)` gives the pinned TN10 parameters (version 2, timestamp deviation tolerance 132 seconds, maximum 16 direct parents, maximum block level 250). The clock is supplied explicitly, so offline replays never depend on the wall clock. Custom replay limits are explicit data and are never fetched from a network.

Canonical shape and identity are prerequisite wrapper guards: malformed bytes/fields or bad-length identity return `.MalformedHeader`; a valid-width digest mismatch returns `.IdentityMismatch`. These are separate from the ordered upstream header rules.

The pinned isolation rule order, with typed diagnostic values, is:

1. `WrongBlockVersion(actual,expected)`.
2. `TimeTooFarIntoTheFuture(actual,max)`: timestamp must be at most the supplied time plus tolerance * 1,000 ms, with equality accepted.
3. `NoParents` or `TooManyParents(actual,maximum)`: only level zero/direct parents. An absent level zero counts as no parents.
4. `OriginParent`: one direct parent is exactly 32 bytes of 0xfe.
5. `InvalidPoW`: actual public proof above the compact target declared by that header.

An accepted proof returns `.Accepted(level)`, where level is `max(max_block_level - bit_length(pow_uint256),0)`, and the 256-bit proof digest is interpreted in little-endian order. This outcome says **only this bounded isolation check passed**. There is deliberately no skip-proof option. For unrepresentable clock arithmetic the replay interface returns `.UnsupportedParameters`, and for inherited proof/serialization guards (including zero target, exponent >34, zero matrix seed or eight-attempt rank limit) it returns `.UnsupportedProof` rather than an invented protocol rejection. Fully typed invalid shape is rejected separately before metadata checks.

The implementation uses `kaspa_header_parser` and `kaspa_pow` from the v0.9 canonical `core-workspace` as explicit dependencies. There is no copied hash or proof algorithm here; the standalone test script stages those exact dependency sources temporarily into the same workspace.

## Public evidence

Five complete already-archived TN10 headers from `live-header-fixtures/fixtures/tn10-getblocks.json` are tested as canonical preimages. The separate Python fixture generator rechecks the previous proof oracle with its published cSHAKE/matrix vectors and independently computes the header identifier, proof and level. It checks every accepted historical input at the exact timestamp-equality boundary, with a deterministic replay clock.

Expected and observed block levels are 17, 17, 15, 20 and 15, in archive order. Three further known cases test a replay clock one millisecond too early, one predetermined timestamp mutation with unchanged archived nonce (result: InvalidPoW), and reuse of the original identity for changed bytes (IdentityMismatch). No nonce search. Full source hash, expected proof bytes, replay times and outcomes are in fixture-manifest.json.

Eight additional declarations exercise first-error precedence, empty/excessive direct parent counts, exact origin digest versus adjacent/higher-level values, two-way timestamp boundaries, bounded clock arithmetic, malformed shapes and identities, little-endian bit length, and explicit policy overrides. Synthetic metadata fixtures use deliberately unsupported zero target, so none can accidentally produce acceptance.

## Pinned upstream paths

- `consensus/src/pipeline/header_processor/pre_ghostdag_validation.rs`, SHA-256 `7a1ca0ec2032d5fd8ed042c30d2ec1bb070a51ba1b918b6d48c68d07083fb767`: ordered isolation checks.
- `consensus/pow/src/lib.rs`, `5bd2384bf40b6fe087d66c7227179450a02d928cf480b5a4338c7fde79bb10bb`: proof and block-level formula.
- `consensus/core/src/config/params.rs`, `dde48b628f602de112eb999285901257347f74f7c3811caa8e8eb016e2ded233`: current TN10 parameters.
- `consensus/core/src/config/bps.rs`, `83d237e2160d7ccb6d4400bc0cf32e4409ae67aef751559344bc533e2b625957`: parent limit derived and clamped at 16.
- `consensus/core/src/config/constants.rs`, `e7994573e3cd7fa8e558ef12dd7366beb1a1ef2579a7093fe6666c793a5ea5e1`: timestamp tolerance.
- `consensus/core/src/blockhash.rs`, `5da383868cccf60c7717493e9a09aca4c30c24b0d93d58ab6775af57ff822728`: ORIGIN constant.
- `consensus/core/src/header.rs`, `386a4fe50109c203a62b2f2549bb3a8c651482dbac5537ec35c6795312005d33`: direct parents are level zero.

## Reproduce

With verified Blood 0.0.22 and isolated native Clang 19.1.7 on PATH:

```sh
python3 generate.py --check
bash test.sh
```

The generator is read-only in --check mode; it reuses the independent earlier Python/libnettle oracle. The stock source-only test harness copies only implementation dependencies and this module (not dependency test fixtures), runs check, VM, dev and release native tests, then lint. It prints and leaves its temporary test workspace for receipt inspection. There were 16/16 actually executed and passed in every lane; see VERIFICATION.md.

## Not implemented

Parent existence/status, invalid ancestors, parent antichain, required difficulty/DAA and past median time, fork/config activation selection, GHOSTDAG, mergeset size, blue score/work, pruning point or body/state validity are **contextual** or separate rules and are not proven here. Higher-level origin or duplicated nonorigin direct parents are not rejected by these four pinned pre-PoW checks (demonstrated by fixtures), so full admission must never rely on this result alone. Genesis initialization is a separate consensus path and is not admitted by ordinary header isolation. The proof backend is deliberately bounded and has an experimental compiler/runtime; no production security, live networking, mining or signing claims.
