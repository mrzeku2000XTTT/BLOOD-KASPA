# TN10 proof/snapshot content binding and request refusal

A bounded addition to the independent Blood node's pruning IBD path.
Stable Rusty Kaspa v2.3.0 (`2607c4629fe3eddad4e957247c6955358fc96e04`).
It does **not** turn a complete proof transport into permission to acquire
or import a fresh pruning UTXO state. It does bind the exact proof terminal
header, its UTXO commitment, our sealed source generation and a local
staging plan. No new peer decoder, MuHash implementation, database writes,
current state authority, or public-network connection.

## Exact upstream ordering

See `protocol/flows/src/ibd/flow.rs` in the immutable official source
(SHA-256 pinned in the verifier). Its header-proof IBD branch:

1. verifies the relay version and validates a downloaded pruning proof in
   the current consensus, with relay blue-work metadata;
2. obtains the actual proof point as the **last header of level 0**;
3. rejects genesis and the same current pruning point;
4. checks a real genesis-to-proof-point pruning history list, finality,
   level-root pruning-point consistency, and trusted anticone/metadata;
5. applies the proof/trusted history in staging, syncs and validates headers,
   checks pruning-point consistency, timestamps, and exact staged point;
6. commits staging consensus and reacquires its session, synchronizes and
   verifies the SMT first, then requests the new point's UTXO snapshot;
7. uses the exact RequestPruningPointUtxoSet point, streams MuHash, imports
   after successful validation, marks the set stable and resets index state.

The current Blood node has no ordinary-peer complete independently
validated proof, trusted-history/SMT authority, or committed current
predecessor state. Do not manufacture an authority flag or call
`clear_pruning_utxo_set`. The existing complete transport result is a
necessary diagnostic, not any of these later stages.

## New Blood path

- `observe(ProofReview)` consumes the existing opaque receiver result.
  It checks the actual level-zero terminal header identity and derives the
  root from its decoded header, never a supplied root. Hash canonical header
  bytes and the ordered, interned proof rows into domain-separated
  `KBPPSPF1`: point/root, chunk/reference/header counts, each header hash and
  canonical SHA-256, number of levels, ordered row lengths and u64 indices.
  This identifies canonical receipt content, **not a TCP transcript hash**
  or authenticated remote node identity. Local bounds are 4,096 refs and
  128 unique headers, not official deployment limits.
- `bind` joins that digest to fixed-length generation/source/lifecycle/
  candidate/local/declared/target identities using domain `KBPPSCP1`.
  This is a **content-only** scope, not a consensus capability. In the
  native hook, all fields come from the same pre/post independently
  reopened node View and existing terminal/request plan. An absent/mismatched
  ordinary source header cannot be promoted as an authenticated commitment.
  Configured local genesis is separately compared with real network
  parameters, canonical header and empty MuHash state.
- `check_manifest` requires the staging `source_generation` field to equal
  this entire proof-scope digest (not just the raw active-generation hash),
  matches the exact terminal point/root and canonical decoded header, and
  recomputes the staging manifest pin. The prior immutable staging package
  still commits every raw chunk and count.
- `verify_plan` accepts only that prior opaque `LocalPlan`, checks its
  manifest and root/row/chunk/digest bindings, and runs the existing exact
  checkpoint/WAL replay before producing an opaque local review receipt.
  It does not grant any current authorization. The prior stage uses its
  own ordered local WAL transactions and empty/nonempty MuHash validation.
- Both `current_request_allowed` and `current_adoption_allowed` **always
  return false**. No request bytes can be emitted by this module. The
  observed exact root, proof-scope pin and blocking state are information
  for a later genuine current authority gate, never permission.

`overlay.py` adds the diagnostic to the existing literal-loopback proof
progression command after that command's pre/post generation, source,
locator, lifecycle and terminal checks. It copies the two exact libraries
into an existing disposable native source stage; no extra network path or
fixture bytes. It retains all existing refusal/status fields and adds
`snapshotProofDigest`, `snapshotCommitment`, `snapshotHeaderCanonicalPin`,
`snapshotScopePin`, `snapshotContentSourceMatched`,
`snapshotRequestBlocker`, and `snapshotRequestEligible=false`.
It does not accept a caller-supplied current root, candidate, source,
lifecycle or planning authority. For ordinary source headers, the native
hook rechecks actual pinned source canonical bytes and verified fixed-PoW
context; that alone is not consensus/trusted-history authority. Transport
network and protocol negotiation remain with the unchanged actual
loopback client; an offline `ProofReview` itself does not encode peer
network identity. Prior isolated wrong-network/route and stale-generation
controls are not re-claimed as new live transport tests here.

## Reproduction and independently calculated receipt

With local verified Blood 0.0.22 and pinned stable Rusty Kaspa source:

    python3 verify.py --source /path/to/pinned-rusty-kaspa

No network. The verifier hashes all reused production sources, the four
upstream files, original official-genesis captured messages, canonical
genesis fixture and previous actual 24-row persisted candidate receipt.
It checks all 254 original frame bytes: 251 proof messages, DoneProof,
empty UTXO chunk and Done. It reconstructs their exact byte encodings,
then invokes the unchanged Blood proof receiver on the actual bytes.
Independent Python recomputes the actual genesis hash, root, proof
fingerprint, source scope, exact staging manifest and final physical
checkpoint. This is an original official Rust binary's archived transcript,
not a new live Rust node execution or full compiled proof consensus parity.

Both Blood engines test the actual proof, including complete current
candidate point mismatch and wrong route/protocol refusal; wrong active
generation, lifecycle, arbitrary raw generation replacing the scope,
wrong root, changed header bytes and bad manifest are refused. Positive
local genesis content binds to the genuine captured current-candidate
receipt but cannot be mistaken for its different declared point. Actual
empty UTXO payload + Done produces exact local stage and replayed WAL
(2 records). An unrelated detached scope/plan is refused. Compiler
refuses forging a private bound proof-content object from another package.

The standalone fixture proves exact content composition. The isolated
native-source overlay can be checked/compiled independently by the shared
runtime owner; it is not evidence of a new genuine non-genesis proof,
current snapshot acquisition, full native TN10 sync, or on-disk adoption.
