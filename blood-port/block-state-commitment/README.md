# Block-bound UTXO commitment review (Blood)

A bounded offline composition of actual canonical block/header/body decoding,
isolated header proof and body-rule validation, authenticated-context subset
checks, past-source transaction membership, MuHash commitment replay and
durable state journal. It is **not full Kaspa block validation or network
admission**.

## Exact pinned behavior

Rusty Kaspa v2.3.0 checkout:

- `consensus/src/pipeline/virtual_processor/utxo_validation.rs`,
  `calculate_utxo_state`: add selected-parent coinbase and accepted
  consensus-ordered mergeset transactions at the candidate POV DAA score.
  `verify_expected_utxo_state`: compare actual finalized multiset to
  candidate header UTXO commitment; separately recompute KIP-21
  accepted-ID/sequence commitment, verify reward, pruning, selected-parent
  order, and candidate body's own transaction contextual validity.
- `consensus/src/pipeline/virtual_processor/processor.rs`,
  `commit_virtual_state`: one WriteBatch for UTXO diff, virtual state,
  selected-chain changes.
- `consensus/core/src/hashing/header.rs`: canonical header and block hash.
- `consensus/core/src/hashing/tx.rs`: canonical transaction hashes and IDs.
- `consensus/src/pipeline/header_processor/pre_ghostdag_validation.rs`
  and `consensus/src/pipeline/body_processor/body_validation_in_isolation.rs`
  (also documented in the prior Blood block-validation and
  block-body-validation packages).
- `consensus/core/src/muhash.rs`, `crypto/muhash/src/lib.rs`:
  exact UTXO commitment preimages and incremental hash.

Important: the candidate block's UTXO commitment represents accepted
**past** transactions from its selected parent and ordered mergeset.
It does not mean to apply the candidate's own body to the predecessor
UTXO set. This adapter deliberately validates the candidate's own body
hash/isolated structure separately; only authenticated past-source
acceptance entries enter the state transition.

## Review gate and mutation API

`TrustedContext` must be independently authenticated by the caller:
candidate and predecessor block IDs, predecessor UTXO root, expected
sequence commitment and pruning claim, complete bounded DAG and its
expectations/work/time/status/sample membership, consensus-ordered mergeset
IDs and accepted transaction references, virtual marker and current
replay clock. The `complete` Boolean is only a caller assertion, not
cryptographic evidence. Full contextual authorization and source-block
qualification remain external.

`review(target_wire, source_wires, accepted, trusted_context)`:

1. Uses the actual previous bounded P2P `decode_block`, which recomputes
   canonical header identity, full transaction hashes and ordered body
   Merkle root, matching body to its header. Validates the declared-target
   header proof/isolated rules using the actual prior `block_validation`,
   then independently invokes `block_body_validation` on the exact
   canonical body preimages. Does this for candidate and every supplied
   source block.
2. Requires expected candidate sequence-commitment/pruning bytes and
   actual contextual-header subset checks, including DAG parent relation,
   supplied DAA/work/difficulty/score expectations, median sample checks,
   selected-parent selection and its required first-parent order for
   Toccata chain qualification. These are **supplied authenticated
   expectations**, not independent DAA-window/GHOSTDAG derivation.
3. Derives exact mergeset **membership against the complete supplied DAG**
   with the previous actual reachability package: selected parent plus the
   candidate past excluding selected parent's past. Rejects missing or
   extra source IDs, duplicates, target-as-source and duplicate direct
   parents. Source rows must be UTXO-valid in this deliberately narrow
   path, and their status, actual header timestamp, work and complete
   direct graph edges are checked against the supplied rows. It does not
   derive the consensus ordering; the caller's authenticated source order
   is the required order.
4. Requires first source's actual canonical hash and header UTXO commitment
   to match authenticated predecessor identity/root; ties it to actual
   selected-parent choice. Each accepted transaction must bind to
   an ordered source index/ordinal and matching actual ID, full hash and
   canonical preimage. First accepted entry is selected-parent coinbase,
   no further source coinbases are admitted. Candidate's own body cannot
   become a source. Authenticity of acceptance and scripts/rewards is
   still the caller's responsibility.
5. Produces private Review only after all those gates. `prepare` accepts
   only this Review, a complete canonical snapshot witness and selected
   chain metadata: old highest-index row must map to actual predecessor;
   new highest must be exactly next index and actual candidate; retain
   all former chain mappings; require exact trusted next opaque marker.
   It calls actual `committed-utxo-replay.prepare` using header DAA score,
   pinned 10-BPS context parameter defaults and the two actual decoded
   header UTXO commitment claims. This executes exact accepted state replay,
   incremental MuHash, independent full-state root rebuild, canonical
   snapshot and journal plan checks. Invalid roots never produce a
   mutation plan.

`create` requires a verified Review and exact predecessor metadata, then
uses prior committed creation root gate. `commit`, `inspect`,
`checkpoint`, and pure `classify` use private validated Plan and actual
prior durable journal/committed-state checks. Retrying the exact after-image
does not append twice. `restore` requires rerun Review on the authenticated
source context and the caller's retained exact before-image; `prepare_inverse`
only accepts that exact valid forward after-image and restores the original
state/root at a fresh increasing journal generation. The body-root evidence
is the original forward candidate body even for inverse. No automatic
incomplete-tail discard is exposed here; prior journal state reports it as
blocked and requires explicit caller reconciliation.

## Tests and independent fixture generation

```sh
mkdir -p /path/to/workspace-scratch/block-state-tests
export TMPDIR=/path/to/workspace-scratch/block-state-tests
python generate_fixtures.py
python run_tests.py /path/to/blood vm
# Configure verified LLVM 19 native stage / BLOOD_CC.
python run_tests.py /path/to/blood native
```

Harness stages actual prior source bytes offline, verifying byte-identical
duplicate header, transaction, Merkle sources. It only adapts **temporary
manifests** so the existing body isolation package uses the single identical
transaction codec dependency already needed by the P2P parser, and strips
standalone reachability toolchain/test-only context dependency lines as in
earlier staging harnesses. Earlier source/manifests are unchanged.

Independent fixture generator uses the previous artificial accepted TX
hash/byte vectors and independently computed UTXO roots, Python standard
library canonical header and body Merkle hashing, and prior independent
libnettle public KHeavyHash/PoW oracle in read-only `--check` mode. Five
fixed synthetic headers have declared easy compact target 0x2100ffff
and fixed nonce 0; the independent oracle verifies each proof, never
searches nonces. This deliberately easy fixture is **not the TN10 network
difficulty or any actual network block**. The archived proof oracle also
rechecks five genuine prior public vectors without fetching anything.
One pinned public full TN10 genesis block bytes specimen independently
decodes to its expected header ID; ordinary header gate rejects it (the
genesis special case is intentionally not admitted by this package).

Synthetic selected-parent source contains its coinbase and a mature
synthetic v0 spend. Second source contains a different coinbase (not
accepted) and a v1 transaction consuming the first spend's output. The
candidate own body contains only a separate coinbase and is never applied
to calculate its own UTXO root. Actual header claims correct roots from
prior independently computed public synthetic oracle:

- Before: 9e15d8be78958275a9d95d0309ed7db3f211c6b4d442c49cd8cf5ccf1d40faef
- After: da3fd32638cbb570ab18b3432595260d43fb67f71a91cac031aa0a120d828468

Final **11/11 selected pure VM, 13/13 native tests passed; compiler check
and lint clean**. Tests include mismatched canonical header identity,
Merkle/body failure, separately valid hash but invalid first-body entry,
context/seqcommit/pruning mismatches, wrong predecessor root, actual source
row mismatch, missing merged DAG member, accepted source-order tampering,
wrong actual candidate claimed commitment despite valid isolated proof and
body, and exact correct native state plan. Native TempDir test exercises
wrong-claim/metadata refusal (unchanged disk bytes), create, commit, full
root and selected-chain witness, exact-restore idempotent retry, checkpoint,
durable inverse at generation 2 and idempotent inverse retry. A full valid
three-PoW-check + MuHash inverse + journal prepare in one VM test exhausted
default 64 MiB allocation budget, so that exact integrated success case
runs on native; VM still independently verifies review and wrong actual
header-root refusal. No limit raised.

## Remaining limitations

- All data offline and synthetic except pinned public archive fixtures;
  no live network, node-state data, signatures, private keys or funds.
- No independently authenticated header chain, derived DAA/GHOSTDAG
  difficulty or consensus mergeset ordering, KIP-21 sequence commitment
  recomputation, actual coinbase reward, source qualification or full
  candidate-body contextual script/covenant verification. Matching a
  provided sequence commitment or predecessor root is not proof of
  provenance. The test synthetic declared-target gate is specifically
  not mainnet or TN10 admission.
- Only UTXO-valid post-Toccata ordinary source bodies; no genesis
  admission, legacy source compatibility, disqualified source handling,
  pruning bootstrap, or broader chain rewrites; simple exact selected-
  chain extension plus inverse only. Max 16 sources and aggregate 2 MiB
  wire, previous storage/state caps; all laboratory limits.
- No actual RocksDB migration, virtual-state serializer, authenticated
  durable proof receipt, inter-process locking or full crash proof at
  this combined level. Prior journal/actual committed replay modules have
  separate cut sweeps; this adapter's own native tests verify actual
  durable outcomes, not additional simulated hardware cut counts.
  Caller must retain and authenticate predecessor/target proofs,
  original intent and canonical preimage, and independently establish
  authorization and outcome reconciliation.
