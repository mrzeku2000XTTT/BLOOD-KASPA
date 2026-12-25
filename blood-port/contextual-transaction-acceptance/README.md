# Contextual transaction acceptance (bounded, offline, root anchored)

New independent integration layer over the actual Blood general script executor,
typed transaction isolation/mass, materialized UTXO state, MuHash and public hash
codecs. No previous module changed. The input is an ordered authenticated
**non-coinbase accepted-past subrange**, not a block proposal, unsigned-wallet
demo, arbitrary script verdict, network acceptance, or a production node.

## APIs

- `identity(tx)` and `canonical_preimage(tx,full)` implement exact pinned
  typed v0/v1 hash encoding, including v1 covenant presence byte, authorizing
  input LE u16 and covenant ID. Version/compute-commit tag mismatches refuse.
  v0 identity excludes witness, sigops, storage commitment; v1 rest also
  excludes the payload and budget, and combines keyed BLAKE3 payload/rest
  digests. Full hash includes actual witness/commit/bindings/conditional v0
  or unconditional v1 storage commitment. Rust public hashing cases #3,
  #11 and #12 plus actual covenant-bearing independent preimages are tested.
- `apply_order(base_rows,sources,refs,txs,anchors)` checks authority first,
  exact source roster and increasing source/ordinal order, duplicate IDs and
  exact original supplied transaction ID/full-hash witness. It recomputes
  the complete predecessor MuHash before processing any transaction; no
  externally supplied spent-script/fee/validity witnesses enter the executor.
- For each transaction resolve every previous output from the actual evolving
  materialized state; invoke the general-program executor on every actual
  signature-script/SPK pair (including supported P2SH and covenant programs);
  compute independent monetary totals, check contextual storage mass against
  both actual commitment and script context, and compute noncontextual
  compute/transient mass with pinned native 10 BPS factors. New output
  identities, amount, script/version, covenant ID and accepting POV DAA are
  derived from actual validated typed transaction and context. No caller
  output-record choices.
- Stage immutable UTXO diffs only after all scripts for that transaction
  succeed. Check full new record witness against independently materialized
  state, cancel spent intermediate outputs in net diff, reapply net diff
  against original state and compare, rebuild exact successor MuHash and
  compare its independently authenticated expected root. Return an opaque
  `Proof` only after all gates pass; a refusal returns no partially advanced
  state. Input source body cannot spend another transaction in the same
  source block; later source dependencies may resolve against actual
  preceding accepted-past outputs.
- `verify_incremental(proof)` separately applies actual MuHash net diff,
  compares rolling commitment and state, and reverses the exact net diff
  to the original state. This separation lets the consumer choose whether
  to repeat expensive field inversion in its own diagnostic invocation.

## Required authority and limits

The caller must authenticate roots, complete prestate, source block context,
source transaction membership/order and remaining source rules, current
activation and parameter selection, and separately reconcile omitted
coinbase accounting. The interface requires explicit presence of both roots
and affirmative authority for all these externally established facts. These
are **attestations**, not cryptographic authentication by this module.
A successful proof authenticates the supplied full row sets to the supplied
roots, but cannot authenticate their chain provenance. A caller-created root
or Boolean alone is not a consensus-qualified anchor.

Scope current post-Toccata native 10-BPS defaults only, no non-native lane/gas,
non-canonical or untrusted wire, or coinbase issuance. Input accepts typed
transactions, not peer protobuf; earlier transport decoder supports a narrower
non-covenant subset and is not falsely claimed to decode covenant wire. Pre-
Crescendo historical Go archive transactions may need different activation,
mass and hash rules and must not be admitted by asserting these current
rules. Same-source body order and coinbase/trust are assumed externally,
with same-source chain and identity checks enforced on the supplied subrange.
No full source body validation, DAG consensus, transaction mempool/fee policy,
durability, consensus status mutation or automatic chain selection here.
General executor inherits its VM/stack/instruction, unknown previous-version,
unsupported chain accessor, deprecated ZK and v0 covenant boundaries. Local
module limits: 32 transactions, 16 sources, 256 state rows, 1 MiB total
canonical full preimages and 1 MiB row bytes, 8192-byte script hash input
cap, 128 inputs/outputs each, strict signed DAA range. Explicit complete
prestate excludes zero-value/malformed records; output collision refuses.
Actual low-level resource errors may differ from upstream full validation's
order; success guarantees only implemented checks, never full block/DAG
acceptance.

## Verification

`generate_vectors.py --check` recomputes pinned upstream Rust public hash
expected values, independent exact Python transaction canonical hashing, BLAKE3,
MuHash row preimages, monetary totals and noncontextual mass. Current archive
source SHA in generator. All data public or fictional: one real original
upstream v0 P2PK witness, real original upstream v0 2-of-4 P2SH witness,
and a new **unsigned synthetic program** chain using four genuine non-signature
script executions. No new signing, private keys, live UTXO lookup or network.
The synthetic v1 two-source chain consumes an intermediate covenant output,
keeps the continuation and creates a genesis covenant binding; the original
public v0 proof is tested with synthetic appropriate later context and
not an actual source block. `fixture-manifest.json` records independently
computed expected identities, roots, fees and each mass dimension.

Test isolated source-only dependencies with pinned Blood 0.0.22 and clang19:
`TMPDIR=/disk/path bash test.sh --native`. The full original public 2-of-4
script plus state transition is separately staged for native; explicit VM
probe is available via `--probe-vm-full` (never counted as pass if refused).
Check `verification.log` and any probe log for actual results.

Observed verification: final Blood check/lint successful (three style/large-copy
advisories, no lint failures), VM 25/25, native 27/27. Full original public
2-of-4 script plus state VM probe explicitly refused at 67,108,864 byte-work
limit (zero passed), retained in `vm-full-probe.log`. Native 2-of-4 passed.
Synthetic two-source v1 aggregate fee 3,000,000 sompi, storage 150, compute
1118, transient 2592; four successful actual script pairs. Public original
v0 P2PK fee 10000, storage144, compute2036, transient1264; native original
v0 P2SH fee10000, storage0, compute5250, transient2080, four actual signature
attempts, 400304 used script units. The native and VM main tests are offline
and synthetic-context state proofs, not broadcasts or trusted real chain
admission. This is a component milestone.
