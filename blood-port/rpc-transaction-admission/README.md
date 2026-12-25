# Blood-native bounded RPC transaction intake and dependency planning

Pinned Rusty Kaspa v2.3.0; Blood 0.0.22. Offline, no RPC server/client, keys,
signing, funds or broadcast. This is not a live mempool or current chain
admission implementation.

## Native functionality

* `decode_wire` / `encode_wire` implement the standalone protobuf
  `RpcTransaction` message in upstream `rpc/grpc/core/proto/rpc.proto`.
  Outpoint IDs and subnetwork IDs are RPC hexadecimal strings, signatures,
  scripts and payloads are hex strings, script version and v0 sigop/v1 compute
  budget are checked before narrowing. Native version 0 and version 1
  ordinary transactions with no covenant binding are supported.
* `from_fields` validates typed, caller-provided fields and refuses
  inconsistent commit variants before they can be lost in the canonical
  projection. `from_canonical` verifies exact full canonical preimage bytes.
  Both call the existing sealed mempool candidate preparation and check
  consensus isolation and noncontextual mass limits. The protobuf bytes are
  **not** the consensus hash preimage; all IDs and full hashes come from
  the latter, never caller-provided RPC verbose identity. `Draft` is opaque.
* `mass_alias` ports the pinned JSON mass/storageMass compatibility rule
  for already typed values: either is required, both must match (including
  zero). This function is not a JSON parser.
* `review` distinguishes entirely unsigned, partly filled witness and
  present-but-unverified witness. Storage mass is declared, not computed;
  fee, signature validity and admission remain false.
* `review_fixture_economics` requires the existing opaque archived
  `Bound` and matching complete authenticated `FullState`. It verifies
  all exact inputs are present in that specific historical fixture root,
  checks checked-integer conservation and computes historical storage
  mass with parameter 10,000. It calculates the historical coinbase
  maturity/relative-sequence checks separately. It never marks an unsigned
  or signed draft signature-verified or accepted. It supports native v0,
  no covenant input, locktime0, no payload/gas, exactly that historical
  profile, not current TN10 fee quotation.
* The bounded graph stages drafts in any arrival order, tracks exact
  previous outpoint ownership, checks producer output index, rejects
  duplicates, alternate witnesses for the same transaction ID, conflicting
  inputs and cycles. It deterministically topologically sorts by lexical
  hash and distinguishes multiple distinct output edges from the same
  parent. Non-cascading removal preserves children; cascading removal is
  explicit. Graph planning is not authenticated UTXO existence.
* `evaluate_fixture` creates a fresh sealed fixture mempool at the exact
  supplied archived root, classifies authenticated-absent input references
  as held-parent or missing-external, leaves unsigned/partial drafts out of
  the ready set, and calls existing authoritative fixture
  `submit_fixture` only for fully populated drafts with all exact rooted
  inputs. `ready_queue` is the existing deterministic integer fee-rate
  ordering of genuinely validated fixture candidates, not fabricated rank.
  There is deliberately no automatic conversion of a staged parent's
  output to an accepted UTXO. A later true authenticated state must be
  supplied for re-evaluation. Current signed evidence can instead be
  inspected through `current_policy`, which uses the exact captured
  producer/signature context and explicitly retains closed current
  admission/membership gates.

## Verified evidence

* Ten VM tests and fourteen native tests. Both check/lint clean. Six
  external compile-only malicious-caller probes refused: private helper,
  sealed draft/graph constructors and private draft/graph/evaluation fields.
* Independent Python field-number/varint/hex encoder from pinned Rust
  schema; exact original canonical IDs/full hashes for public historical
  source row688 and current signed two-input rows26,65; unsigned v0,
  unsigned v1 with maximum sequence/lock time, and deliberately invalid
  partial-witness draft. Canonical and RPC round trips exact. Twenty-one
  explicit malformed/unsupported packet cases, plus wire-size bound,
  uppercase hex normalization/reordering, typed mass aliases and
  duplicate-input/mass-variant negatives. These RPC projections are
  generated from the original public transaction bytes; they are not
  claimed to be captured RPC packets or an executed Rust protobuf codec
  differential.
* Native graph of **seven genuine captured public TN10 transactions**:
  originating rows21/26/62/65/99, with all six exact dependency edges
  matching independent Python topological oracle; no current state admission
  implied. The two distinct actual complete signed current contexts have
  two separately verified signatures each and pass conditional relay fee
  policy, but authenticated memberships remain zero. Passing the wrong
  signed transaction for an ordinal fails exact identity.
* Real, rooted Custom450 archived source688 accepted-past state with
  **1,158 exact UTXO rows**: original signed source transactions 688,
  690, 687 and 689 all have their genuine independent input records in this
  same root. They validate local permissive fixture context, ready order
  689 (fee2/mass2036), 687 (1/1667), 690 (1/2036), 688 (1/2036).
  Current strict fee policy rejects all four older low-fee signed
  fixtures. Genuine later original source1984 remains missing at that
  earlier root (a counterfactual local check, not evidence of historical
  mempool state). Source688 signature removed for unsigned-only rooted
  economics: 22,000,000,000 input, 21,999,999,999 output, fee1, storage0.
  Mutated storage commitment detected; overspend rejected; no signature
  or mining readiness claimed for the unsigned draft.

## Bounds and differences

Strict decoder takes the known-field subset with minimal varints, no
duplicate scalar fields, no unknown fields, no verbose submessages and no
covenant output. This is intentionally narrower than prost's general
protobuf parsing. Missing proto3 default scalars are handled; required
outpoint, script message and 20-byte subnet are enforced. Current scope
native ordinary subnet only; coinbase, lane/subnet gas, covenant, verbose
metadata, optional RPC signing payloads and actual submission envelopes
not accepted. Wire cap 262,144 bytes, canonical cap 65,536, 128 inputs
and outputs, 8,192-byte script. Graph cap500 and 8MiB canonical draft
bytes, BTree exact ownership and bounded scan; no full-node-scale
performance claim. The graph's shared input reservation is stricter than
upstream distinct orphan/ready ownership and excludes local RBF (already
implemented separately in mempool-validation). Waiting graph candidates
are not inserted into the actual fixture mempool orphan table.
No mempool-produced provisional UNACCEPTED_DAA semantics, descendant
admission, randomized eviction, mature transaction selection, real
broadcast or full current chain authority. The ready queue sorts only
validated candidates admitted under the explicit local cap and policy;
it is not Rust's floating frontier implementation or a mining policy.

## Reproduce
From repository root on a fresh source-only clone, run
`python3 blood-port/cli-replay/fetch_public_corpus.py` first to restore the
allowlisted pinned public upstream reference corpus.

Use pinned Blood 0.0.22 in environment with appropriate LLVM/Clang 19 for
native. The dedicated runner stages isolated canonical source dependencies.
`python3 materialize.py` restores only absent exact source fixture/receipt
from checksummed deterministic ASCII checkpoints; refuses overwrite.
`./test.sh --native` checks and lints, runs VM/native; `./test.sh --probe-visibility`
checks six external privacy failures, never executes those caller probes.
`generate_vectors.py --check` verifies byte-for-byte regenerated source
fixtures from pinned local original historical archive, canonical public
TN10 body source, and independently materialized prior mempool fixture
generator products. See receipt for source-file SHA-256 and vectors.
