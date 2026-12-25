# Current TN10 durable candidate evidence, not current-state admission

Blood 0.0.22 namespace `kaspa.node_candidates`, package
`kaspa_node_candidate_storage`. A generic bounded local storage
interface for the existing actual TN10 header/body pipeline and DAG
relay evidence. It stores **candidate evidence only**. It does not
write current TN10 accepted block status or the active UTXO state.
The observed current source is the pinned public capture already
used by the preceding packages, SHA-256
`e04a16f1c021b0aea8b1fb1935755080934c8472da41fb7ec081b44e089b364e`
and the 251-header bundle pin
`f6ece4c1bf1b9c121d7390515d771ac7d1215948fc8cb8f5697f0d5f1d60cfa1`.
Rusty Kaspa v2.3.0 upstream commit
`2607c4629fe3eddad4e957247c6955358fc96e04`.

## Evidence sources and scope

This package accepts opaque typed prior proof sources, not caller-set
booleans, detached public receipt fields, or a hash by itself:

- `pipeline(p,b,source,row)` requires the existing opaque
  `tn10_node_pipeline.Pipeline`, exact verified bundle pin, matching
  original canonical header input and row, actual fixed declared-target
  PoW proof. It records either `HeaderProof` or `BodyIsolated`. For
  the latter it verifies exact same canonical body bytes and prior
  body-digest, validates original header's Merkle root and real body
  isolation again. A wrong/rejected body is never staged as isolated.
- `relay(s,wire)` requires original exact route receipt retained by
  the opaque `tn10_relay_intake.Session`, matching request route,
  payload field, canonical header, original body Merkle, transaction
  count and exact response SHA. It re-decodes canonical full block
  and stores exact routed envelope bytes and canonical transactions
  as `RoutedRootMatched`; this is **not** body isolation or contextual
  acceptance. The routed fixture is real public block data with
  independently encoded historical request response, not claimed
  live peer traffic. The separately validated relay pin retains
  original provenance across later pipeline reveal. No sending.
- All three kinds re-verify canonical header identity/declared-target
  PoW locally on decode; the body and route shape checks are repeated.
  Full DB admission needs complete authenticated context/history/code
  that is not yet available. No fabricated status or permit.

`request_admission(view,p,row)` consumes the independent opaque current
pipeline and calls its actual `prepare_write`. Its successful
*evaluation* returns concrete `WriteBlocked` barriers, not successful
admission. It requires exact persisted current isolated body evidence
if pipeline has one; a staged header alone cannot stand in for a
body now present only in memory. Audited disk-only view is not source
rebound and cannot make catalog updates or claim a live status.
No public writer API for current accepted block or state exists.

## Atomic local catalog

A `KBCAND01` candidate file contains its evidence kind, original row and
route, source bundle pin and block ID, lengths, canonical header,
all original canonical transaction byte strings and exact raw routed
response where applicable, followed by SHA-256. Its file name is
derived from the full object digest. Objective original declared
UTXO, sequence and body roots can be inspected from the original
header, but are not asserted as authenticated state.

The `KBCAT001` manifest is an immutable monotone local catalog: global
revision, previous manifest digest, optional separately verified
archival checkpoint reference, bounded sorted 113-byte entries and
trailing SHA-256. Evidence keys include block ID, source kind, source
pin and route; header/isolated/routed proof records can coexist
without losing provenance. An exact duplicate is not a new entry;
conflicting provenance-slot bytes fail. Prior manifest entries must
remain byte-identical or reopen fails. Evidence count <=64, canonical
body <=1 MiB, bounded current header and route, aggregate object
payload <=16 MiB. Not optimized for a production node or arbitrary
unbounded history.

For caller-owned prefix `X` inside an existing trusted private directory:
`X-candidate-<sha>`, `X-manifest-<sha>`, and `X-active.manifest`.
New immutable objects and immutable catalog are written with actual
Blood `write_durable(..., Stable)`, exact readback and bounded
no-follow regular-file reads. Reused prior objects are only read. A
single stable atomically replaced active catalog pointer publishes
the **candidate evidence and metadata together**, after every
object has been validated. Staging some or all immutable evidence
without the pointer cannot activate it. Exact retry is idempotent;
stale pointer fails, existing wrong bytes are never overwritten,
corrupt active data fails closed with no fallback.

`audit(prefix)` is local bounded disk integrity / header-body proof
review only, with `source_rebound=false`. `reopen(prefix, expected,
archive_ref)` requires exact fresh typed original pipeline/relay
candidate reconstruction and matching independently reopened
archive reference (when set) to produce a rebound view.
`initial/initialize`, `prepare/commit`, `status/items`,
`plan_digest`, and `request_admission` expose the above.
A complete authenticated current-admission producer would need a
separate reviewed writer; this catalog cannot authorize one.

## Reuse actual prior indexed storage; do not create another UTXO store

`checkpoint_status(prefix, kaspa.archive_indexed_disk.Witness)` calls
the existing 64-shard indexed disk `reopen` and returns an opaque
`ArchiveRef` with revision, exact original row/id, root, sequence,
record count and active manifest digest. It is explicitly
`archival_only=true`, `eligible_for_current_tn10=false`. The candidate
manifest can bind that **read-only archival observation**. It cannot
alter, promote, or make it current TN10 authority. On source-rebound
reopen the caller must supply a freshly verified matching archival
reference; absent or wrong reference fails. This is not atomic
mutation of two unrelated storage engines, intentionally: only
candidate metadata changes, and the prior indexed UTXO store
remains untouched.

## Verification

`generate.py` independently packages exact pinned public canonical
headers/body preimages, verifies canonical block hash and same-body
digest and exact routed envelope digest, and derives expected
candidate object and global catalog SHA-256 bytes. `oracle.json` and
`oracle.blood` hold those original byte expectations.

Native full current fixture: the opaque pipeline validates all 251
original declared-target PoW headers and ten same-block isolated
bodies (29 original transactions); one requested routed body joins
the original header-only entry. 12 distinct immutable evidence
slots, two exact catalog generations:
`fcf3464702b9b7f1c1a96be2faa2973eaf7f33935f931eab2f1b8252527f3baf`
and
`0311424e8ff580635e4ea7fcc7f6a07ed3a0609d60b4bd07aad70a172dd71adf`.
Verify partial/full immutable stages preserve prior pointer, exact
reopen/rebind, stale/source absence/corrupted candidate refusal,
every actual candidate's independent admission barrier, zero current
admitted blocks and zero active current UTXO authority.

Native existing indexed archive integration: actual original row4994
6,814-row complete rooted state through the earlier 64-prefix
storage engine; reopen before/after candidate staging and prove
identical exact archival digest and no current admission. This is
not a current TN10 state certificate.

VM tests cover real single-row proof, exact isolated original body
with explicit WriteBlocked, original requested routed evidence,
detached source rejection, malformed/truncated candidate/manifest.
`test.sh vm`, `test.sh native` stage all prior byte-identical sources
and real fixture subsets in isolated workspace. Optional
`test.sh crash` exercises controlled process termination and fresh
rebound restart (see verification); no live system files or peer
connections. Use dedicated workspace TMPDIR. Prior source packages
unchanged.

## Remaining blockers

Independently authenticated current selected-parent/predecessor
statuses, adopted processing pruning state, complete DAA/PMT windows
and clock, complete rooted accepted-past UTXO and merge sources,
contextual transaction checks, exact reward and parent sequence
lanes, recomputation of both body-state commitments, and independent
typed current durable admission authority remain required. No
production or fully compatible node, live DB, keys, wallet, funds,
publication, arbitrary power loss or hostile/conflicting writer
filesystem claim. A process interruption at a known staged boundary
does not certify arbitrary hardware failure during an in-flight write.

For a fresh public checkout, restore the exact compressed public test
fixtures before regenerating or running dependent tests:

```sh
python3 blood-port/tn10-transaction-evidence/materialize.py
python3 blood-port/historical-indexed-state-replay/materialize.py
```

Materialization checks the pinned hashes and preserves matching files.
