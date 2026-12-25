# Genuine non-genesis TN10 pruning level-slice parity

This adds a bounded level-prefix diagnostic **beyond the historical genesis
proof**, without changing the verified full-proof authentication/adoption
gate. The reference remains stable Rusty Kaspa v2.3.0
`2607c4629fe3eddad4e957247c6955358fc96e04`.

The source is not a manufactured chain: it uses eleven genuine headers
from the existing pinned 251-row public Testnet 10 archived capture
(original source indices 3,7,40,61,63,70,119,131,148,154,162). The test
reconstructs exact canonical headers and hashes, recalculates **the original
fixed-nonce PoW only** with the separate Nettle reference, and matches the
original independent proof receipt. No nonce search or fabricated future
header. Testnet parameters remain max block level 250, K=124, M=1000;
there is no reduced/altered consensus configuration.

## Actual Blood integration

`open_slice` invokes the existing exact canonical-header/claimed identity
and PoW checker, holds its results in an opaque source context, and fixes
the configured TN10 genesis and network parameters. A slice may contain
up to 4 consecutive proof levels in the upstream descending order, with
at most 16 headers each. No caller-supplied block levels, proof digest,
color/work or reachability witnesses are accepted.

`review_slice` runs the existing level-local proof GHOSTDAG derivation
on the actual eligible headers:
- exact measured proof level, claimed work and earlier retained parent
  sets, known-parent existence, monotone declared parent work and
  antichain constraints;
- exact compact-target own work and level-work floor, selected parent,
  ordered blue/red merge rosters, score and cumulative local work;
- independently stage/reopen the same retained graph in canonical Blood
  BGDAG010, recheck every color, and query the prior merged interval/
  future-cover reachability index by actual hash;
- strict score-depth M anchors from the higher slice must also be present
  in the next lower slice, and the actual configured depth/tip/parent
  checks are applied to each level using the existing inspector.

The first supplied level row is a *cropped proof-local origin child*, as in
upstream's ProofContext. It is not an independently authenticated consensus
root. A returned diagnostic receipt always has `full_proof_authorized=false`
and `current_import_allowed=false`. Positive observed reachability is only
about the bounded retained proof graph; out-of-slice endpoint is unknown.
Missing remote historical/DAA/context/trust authority is never inferred.

## Native actual slices and executable parity

Independent captured header reference plus compiled exact pinned upstream
Rust functions:
- `calc_level_from_pow` with an exact byte/bit-length representation,
  `level_work` with a bounded integer wrapper (actual tested floors fit
  within u128), and the original `GhostdagReaderExt::block_at_depth` on an
  immutable store double;
- original `SortableBlock::cmp` / `find_selected_parent` compiled over a
  test store of exact independently recomputed local work values;
- original inclusive `is_dag_ancestor_of` and interval/future-cover lookup
  compiled and compared to independent direct graph traversal.

The full native fixture has **19 real header/level occurrences** over
non-genesis levels 21 (2 rows), 20 (6 rows), and 19 (11 rows, genuine
two-branch merge). Python computes exact compact-target work with arbitrary
precision and, because the whole retained DAG is smaller than network K,
independent all-blue work/set/order expectations. This tests the existing
Blood derivation, not a separate fictional consensus implementation.
It compares each hash, actual PoW level/digest, every local GHOSTDAG record,
and the exact conditional retained ancestry.

| Level | Local tip blue score | Local tip work | Actual strict M anchor (source row) |
|---|---:|---:|---:|
| 21 | 1 | 134217728 | 7 |
| 20 | 5 | 335544320 | 3 |
| 19 | 10 | 335544320 | 3 |

Both adjacent anchors succeed in this cropped view. **All three levels
fail the actual non-genesis minimum score 2*M=2000**; the structural
diagnostic returns InsufficientScore. Requests for a level beyond actual
measured PoW and an otherwise locally connected lower slice missing the
upper M anchor also genuinely reject. Nothing approximates a complete
251-level proof or current import.

Native results: 26 original compiled Rust level/floor/depth comparisons,
16 exact compiled selected-parent comparisons, **161 compiled Rust vs
Blood hash-based ancestry comparisons**. Full native test passed with all
19 local records and controls. Reduced genuine VM fixture (rows 7 and 162,
actual level21) also passed: 7 level/floor/depth, 1 selected-parent and
4 reachability reference comparisons, actual PoW and wrong-level refusal.
The VM fixture is intentionally smaller, not a claim of running all
11 canonical PoWs under its resource cap. Both environments have clean
typecheck and zero lint.

## Reproduce

Requires the pinned Blood 0.0.22 toolchain, native dependencies, a
local Rust toolchain, existing pinned reference source and the libnettle
public fixed-PoW oracle dependency. The verifier checks every copied
prior module and upstream source by SHA-256, stages source only in a
temporary package, and runs both actual Blood engines. No network.

```sh
python3 verify.py --rust-root /path/to/rusty-kaspa-v2.3.0
```

Actual output: `verification.txt`. This is bounded actual proof-level
execution and interoperability parity, not a complete reference
ProofContext/RocksDB run, expected historical DAA verification, MLS
superiority or pruning import. The next blocker is obtaining a genuine
current complete proof and independently authenticated historical state.
No public peers, private keys, funds, signer, mining or remote changes.
