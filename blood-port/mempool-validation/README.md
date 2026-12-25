# Blood-native bounded mempool validation / policy model

**Package:** `kaspa_mempool_validation`, namespace
`kaspa.mempool_validation`. New source-only Blood 0.0.22 package for pinned
Rusty Kaspa v2.3.0. It separates consensus isolation, fixture-authenticated
input availability and signatures, relay policy, and local pool state.
No transaction construction/signing, private keys, private wallet data,
network sends, broadcasts or real funds. A local `ReadyFixture` disposition
is a public archive replay laboratory outcome, not current node acceptance.

## Reference policy and implementation scope

Pinned source semantics are recorded with source SHA256s in
`source-receipt.json`. The current 10 BPS profile's separate gas and
compute/transient/storage limits are 1,000,000,000 gas per lane, 500,000
compute, 1,000,000 transient, 500,000 storage. Check compute/transient/gas
before contextual script validation, and storage only when contextual mass
has been calculated. All remain required even when nonstandard relay
policy is allowed. Existing canonical body parser and transaction isolation
port validate exact preimages, original identity/full hash and basic
consensus validity. Coinbase candidates rejected. Current full transaction
context remains unavailable for actual captured TN10 parents; no
acceptance claim.

Default strict relay floor is 100,000 sompi per 1000 normalized mass units:
`fee_mass = max(compute, ceil(transient/2))`;
`minimum_fee = min(MAX_SOMPI, sat_u64(fee_mass*relay_fee)/1000)`,
with zero result replaced by the configured base relay fee and then capped.
Storage does **not** increase the pinned standard relay fee floor. Standard
output script classes are version0 Schnorr P2PK, ECDSA P2PK and P2SH,
recognized by exact lengths/opcodes (not witness execution or key validity).
P2SH signature scanner counts the actual extracted redeem opcodes including
from-stack variants and numeric/nonminimal preceding multisig count; upper
standard limit 15. Malformed parse returns reference zero except a local
parser work bound is unsupported. No invented legacy dust rule. Standardness
checked only with explicit strict policy; `permissive_policy` skips those
policy checks, **not** contextual signature/availability/limits. Local
policy mode is explicit, not asserted to reflect a live node's current
relaynonstd setting.

Ready priority uses normalized full mass
`max(storage,compute,ceil(transient/2))`. Exact wide-integer fee/mass ratio
comparison, then absolute fee, then raw transaction ID. This matches the
monotonic order of ordinary reference fee-rate weights where nondegenerate.
Rust reference stores floating-point `(fee as f64 / mass as f64)^3`, and
may round distinct ratios to an equal weight; the Blood exact rational
comparator is intentionally deterministic and **not** a claim of reference
floating-point tie-bit or randomized block-selection parity.

`Rbf.Forbidden` rejects a recognized existing ready input owner before any
replacement. `Rbf.Allowed` requires a strictly higher fee rate than every
conflicting owner; `Rbf.Mandatory` requires exactly one distinct owner and
strict increase. All checks are performed before preparing a new local
pool; no partial replacement on failed contextual/fee/capacity check. The
actual source corpora do not supply a genuine distinct signed conflicting
pair. Ratio and negative replacement tests pass; a positive real
multi-owner/RBF signature replacement is **not** claimed. Existing
mempool-parent unconfirmed-output DAA semantics and chained descendant
eviction are explicitly unsupported; encountering a known ready parent
with a valid output index is `AwaitingParentContext`, not an invented
accepted UTXO. Invalid index into a known ready producer is
`ImpossibleOutpoint`.

## Opaque fixture pool and orphan handling

`prepare(raw)` accepts exact canonical public preimage and computes
opaque Candidate ID/full hash, typed transaction, noncontextual masses.
`new_fixture_pool(archiveBound,fullState,policy)` checks actual complete
fixture-root authority through the new UTXO availability package and binds
every subsequent action to the same exact original archive header/root.
`submit_fixture` returns a new immutable pool transition, preserving
the original pool. For supported native v0 single/multi-input standard
Schnorr/ECDSA P2PK transactions, verifies every signature from the actual
complete available input set. It uses the original normalized Custom450
Devnet fixture context (coinbase maturity 200, storage parameter10000,
fixture source DAA and relative sequence, locktime0 only). Unsupported
script/commit/version/locktime, missing state, invalid signature, amount
or committed mass fail closed. Not current TN10 consensus contextual
validation.

`register_archive_accepted` consumes genuine opaque verified child proof
only when its rooted child matches pool binding; actual accepted ordinary
IDs become an already-accepted registry. Duplicate transaction IDs,
authenticated absent input or conflicting existing input are distinct
errors. An orphan can enter a separate fixture local orphan pool only if
the genuinely root-authenticated complete state proves at least one
required input absent; missing present-day state is **not** called an
orphan. Reject disallowed orphan, duplicate orphan, overlapping orphan
owners, noncontextual normalized orphan mass above 500,000, or local limit.
`retry_orphan` rechecks an actual saved candidate under a new genuine
fixture-root pool, preserving earlier pool as audit. No silent promotion
across roots or provisional parent data.

The bounded local fixture pool supports 1,024 ready transactions, at most
500 orphans, and 8 MiB aggregate exact canonical preimage bytes. Original
reference full mempool defaults to one million ready and 1 GB estimated
transaction memory, and its capacity policies can make room/evict.
This model's hard-bound reject path does not implement random low-priority
orphan eviction, ready-count eviction, pool graph descendants, expiration,
mining template selectors or background scheduling. Orphan capacity zero
is conservatively disallowed rather than pretending an orphan was stored.
No claims of full Rust mempool behavior outside the implemented subset.

## Real signed public fixtures and outcomes

1. **Actual original archive688**: complete rooted 1,158 UTXO archive state
   (original root `499d9e1403bf7c5bd2c0a845283772543a64e501276735dbe374b4960ee7032c`).
   Candidate original signed tx ID
   `60ff443389f809823f5fffe75d5c8c9fcd012f4ac8da0ccc476528aa26b4162b`.
   Actual available UTXO and signature, fee1, compute2036, transient1264,
   storage0. Strict relay policy rejects minimum203600; permissive fixture
   policy validates genuine signature, context and limits and inserts only
   into the bounded local fixture pool. Repeating actual ID rejected as
   duplicate. Mutating a public original output while preserving its
   original witness is a deliberate **invalid** conflict negative:
   forbidden RBF rejects the overlapping outpoint; allowed RBF reaches
   existing invalid signature and rejects without removing prior owner.
   Mandatory RBF without owner rejects. Actual original child691 accepts
   four genuine archive source transactions; registry created from that
   actual child proof rejects the already accepted source688 tx.
2. **Actual later archive1984 original signed candidate**: its real consumed
   outpoint is proven absent against the earlier complete archive688 state.
   Disallowed orphan rejects, allowed fixture orphan stores exact missing
   key; duplicate and overlapping orphan negative rejected. This is an
   explicitly **counterfactual earlier-root test** of a genuine later
   transaction, not a historical mempool event or archive decline.
   Rechecking the exact same original signed bytes against the actual
   complete archive1984 source root proves input availability and validates
   actual signature, fee1 and storage4583; normalized priority mass4583.
   Earlier fixture orphan pool remains unchanged for reproducibility.
3. **Actual current TN10 genuine two-input distinct transactions**, captured
   rows26 and65 ordinal1, both genuine Schnorr signatures per tx and
   exact produced-output fee317600, compute3154, transient1736, storage
   631/319. Minimum strict relay fee315400 both, pass standardness and fee
   policy conditional on the already verified produced-output evidence.
   Full normalized mass3154, equal fee/mass, distinct transaction IDs for
   deterministic tie-break. Actual authenticated accepted-past UTXO
   availability is **not** established; both current policy reports retain
   exact outpoint/root requirements and `live_admission_allowed=false`.
   Actual partial row62 ordinal2 retains one genuine input signature and
   missing producer requirements, fee policy not yet fully evaluable; no
   current orphan or accepted status inferred.

No supplied real archive multi-input or conflicting signed witness was
fabricated. These are genuine public original preimages, and the deliberate
negative mutations are not newly signed or submitted.

## API

`strict_policy/permissive_policy`, `script_class`, `p2sh_sigops`,
`normalized_transient/fee_mass/normalized_mass/minimum_fee`,
`standard_relay`, `noncontextual_limits/contextual_storage_limit`,
`rate_cmp/rank_cmp`; `prepare/candidate_id/candidate_full`;
`new_fixture_pool/submit_fixture/next_pool/outcome`, counts, ready order,
`orphan_missing/retry_orphan`, `register_archive_accepted`;
`evaluate_current(capture,row,ordinal,canonical_raw,policy)` checks
original identity against opaque actual capture and returns read-only
policy/availability report. Private candidate/pool/transition state never
exposed through caller setters.

## Verification and hardened authority boundaries

Final source checks and lint clean, **VM 4/4 and native 7/7**, no failed,
skipped or refused cases. Native genuine cases above include actual complete
archived state, all real signature checks, mutation rejection, local pool
and accepted registry transitions, and current genuine signed conditional
policy evidence. VM checks pinned upstream relay calculations, current
normalized dimensions, standard script shapes/P2SH scanner counts, exact
priority ordering and actual archive canonical preimage/mass identity only.
Initial VM test accidentally dropped one byte from copied public ECDSA
class example; fixed exact original literal and reran all tests; initial
failure log kept separate, not counted.

Security hardening: all nonpublic authority/trust helpers are explicitly
`priv fn` in this module and the prior `tn10-transaction-evidence` and
`utxo-availability-evidence` modules. Bare `fn` is not relied on for
privacy. `test.sh --probe-visibility` stages a separate caller package and
runs **10 compile-only negative probes**, all refused: private current
anchor, private producer body checker, private archive validation,
external constructors for opaque Anchor/FullState, and sealed field reads
of Anchor, FullState, Capture, Candidate and Pool. No attempted bypass
was executed. Exact compiler diagnostics in
`external-visibility-probe.log`: unbound_name, privacy_violation,
sealed_field_read. Two prior wrapper attempts rejected actual attacks
but the runner didn't initially recognize all diagnostic names; final
probe covers every case. All prior genuine evidence and availability
tests rerun successfully on explicitly private hardened code, logs in
their package directories.

## Source-only reproduction

Run `./test.sh --native` in verified Blood 0.0.22 + clang-19 toolchain,
disk-backed TMPDIR. It restores exact prior source checkpoints, verifies
independent fixture expectations from actual public original captures and
archive, stages source dependencies (only duplicate identical header
namespace files consolidated in staged manifest), check/lint, VM/native.
`--probe-visibility` executes compile-only hostile-caller rejection
tests. Use compact checkpoint manifest and ASCII chunks (<512 KiB) plus
`materialize.py` rather than duplicate generated original files.
`source-receipt.json` SHA256
`bcd94316f8427c674f278ec89968c85cf5cd28f8bf01fda837016a0c32b5b78c`,
`native-full-tests.blood.native` SHA256
`fb287a23c881ee032f3555dad0891ae82562e836c3d09e1f835a02177d38da68`.
Exact absence-only materialization, matching replay, deterministic repack,
mismatch and symlink refusal in `checkpoint-verification.log`.

Pinned Rust reference:
<https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/mining/src/mempool/check_transaction_standard.rs>,
<https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/mining/src/mempool/check_transaction_limits.rs>,
<https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/mining/src/mempool/validate_and_insert_transaction.rs>,
<https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/mining/src/mempool/model/orphan_pool.rs>,
<https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/mining/src/mempool/replace_by_fee.rs>,
<https://github.com/kaspanet/rusty-kaspa/blob/v2.3.0/mining/src/mempool/model/frontier/feerate_key.rs>.

Fresh source-only clone prerequisite: from repository root, run
`python3 blood-port/cli-replay/fetch_public_corpus.py` to restore the
allowlisted pinned upstream public reference files before running tests.
