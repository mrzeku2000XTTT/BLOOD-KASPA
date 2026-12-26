# Header-bound transaction finality and own-lane admission diagnostic

Blood-native source-only composition against Rusty Kaspa v2.3.0
([2607c4629fe3eddad4e957247c6955358fc96e04](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04)).
The previous covenant-preserving body guard correctly computes the Merkle
root, but the supplied expected root and contextual header DAA were not
bound to the same original header. This package closes that diagnostic
identity gap and adds the original block header-context lock-time loop,
without granting consensus authority.

* `bind` canonical-roundtrips bounded header preimage bytes, recomputes the
  Kaspa header hash, compares the expected header ID, then invokes the
  existing covenant-lane body guard against that same header's actual
  Merkle commitment. Retains the sealed header/body identity, ordered
  transaction identities and exact body resource totals. Changed header
  bytes with an unchanged ID and changed body bytes with the old header
  reject. This authenticates a content identity, **not** PoW, topology,
  genesis ancestry or accepted-past state. Header accepted-ID/sequence and
  UTXO commitments are labeled declared only.
* `review_finality` ports the original header-context body loop in exact
  transaction order: lock0 succeeds, lock below 500000000000 uses the
  bound header DAA; at/above its threshold requires caller PMT, even when
  all sequences are MAX_U64 (the original LazyCell is read before that
  exemption). Nonzero lock must be strictly less than the comparison
  value or all sequences maximal. Reports the first offending tx ordinal,
  ID and input ordinal. Non-time bodies require no PMT. Two time locks
  share one comparison PMT. A supplied PMT is never labeled authenticated;
  the header timestamp is not a substitute.
* `review_own_lane` first checks entire body's finality then invokes
  existing v1 covenant/user-lane fee/maturity/mass/script-budget validation
  for the canonical body transaction, with original own-block DAA as both
  block/POV DAA. This matches the own-block verification rule in
  `consensus/src/pipeline/virtual_processor/utxo_validation.rs`; it is
  **not** merge-set acceptance in a different block's POV. Caller activation,
  UTXO snapshot and PMT are unauthenticated diagnostic inputs. No selected
  parent sequence accessor or deprecated verifier activation is supplied.
  Ordinary v0 and absent/coinbase ordinal are explicitly refused by this
  v1-specific review, not misrepresented as invalid general transactions.

## Evidence

18 independent header/body finality controls: 17 explicitly synthetic,
one genuine public original Custom450 row212 (header DAA210, actual header
ID e34f25e4ee6a8d6568e011b21d1add6c1c90ad708c93ea1fcda8ecf97d7dd7b2,
declared UTXO commitment bb50eae8c724445d5dcbab5df505b986d47fbdec9b4339d4e8315dc547e9023a,
exact original body Merkle, ordered full/ID hashes, mass totals 2036/1264/0;
both original transactions final, no PMT). This old v0 ordinary tx is
verified in separate historical acceptance packages; the v1 lane
diagnostic returns UnsupportedVersion here.

Synthetic controls demonstrate budget0 body isolation succeeds while the
135-byte supplied UTXO script fails runtime 10000/9999; budget1 adds 100
compute mass with unchanged txid and succeeds runtime 10000/19999.
The same body in header DAA999 versus1000 flips coinbase maturity; absolute
and relative locks remain separate. DAA less/equal/greater, threshold
boundary, max sequence, first non-final among two inputs, later invalid
body transaction preventing first own review, missing/equal/passing PMT,
and two timed transactions' shared PMT all covered. Synthetic headers have
no valid PoW/parent authority claim.

The standalone original Rust 1.85.1 adapter compiles the original
complete TransactionValidator header-context implementation, original
LockTimeType/Arg, LOCK_TIME_THRESHOLD, and original BlockBodyProcessor
check_block_transactions_in_context loop with std::cell::LazyCell.
Typed transaction/header fixtures and PMT retrieval are supplied adapters;
the lazy call count and error class/first input/tx ID outputs match all
18 cases. The adapter does not implement parent-body, coinbase-subsidy
or UTXO validation. Separate Blood control cases bind canonical identity
and verify inherited v1 runtime behavior.

Blood 0.0.22 check passed; lint one nonblocking FinalityReview value-copy
advice; VM6/6 and native Clang/LLD19 release6/6. Four external sealed-header/
body read, forged Bound literal and namespace spoof compilation attempts
refused. Fresh source-only stage matches all 66 exact SHA-pinned files.
No full archive replay or binary bundled.

## Reproduction and limits

Fetch exact public reference/corpus prerequisites from repo root:
`python3 blood-port/cli-replay/fetch_public_corpus.py`. Use pinned Blood
0.0.22 and local Clang/LLD19; run
`bash blood-port/header-bound-lane-context/test.sh`. Optional
`RERUN_RUST=1` with RUSTC and native libraries for Rust 1.85.1 reruns the
exact reference. The inherited staged sources are SHA-checked unchanged;
source-only receipts contain public and synthetic fixtures only.

This diagnostic does not authenticate actual PMT, parent topology/body,
PoW, subsidy, caller activation, accepted-past UTXO, pruning or selected
chain. It cannot mint an admission capability, sign, broadcast, write
current state, activate deprecated proof verification or operate real funds.
