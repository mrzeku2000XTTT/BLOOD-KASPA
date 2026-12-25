# Current TN10 node evidence coordinator

Blood 0.0.22; pinned Rusty Kaspa 2.3.0
`2607c4629fe3eddad4e957247c6955358fc96e04`.

This package joins three real offline interfaces rather than inventing
a consensus-permitted status: verified current header/body pipeline,
current captured transaction producer/signature evidence, and strict
routed response intake plus durable candidate evidence catalog. The
current testnet capture is partial. No current header ancestry, adopted
pruning, expected difficulty history, accepted-past UTXO availability,
sequence, maturity, coinbase, or whole-block acceptance is claimed.

## Core interface

- `kaspa.tn10_node_evidence.start(bundle,inputs,visible,batch,route)`:
  constructs the prior sealed relay Session and Pipeline from exactly
  the same opaque verified fixed-target PoW source and frontier plan.
  No caller-populated flags, header statuses, or UTXO authority.
- `offer(mut coordinator,row,canonical_body)`: real queue and bound
  body isolation; keeps bytes/ID for migration. A wrong-root body can
  be corrected; an isolated body cannot be changed. Idempotent exact
  duplicate. It prepares the body in a temporary pipeline before
  changing coordinator state. Own row result remains WaitingHeaders,
  including accepted body isolation. Bounded 64 candidate bodies
  including staged replies and 4 MiB aggregate canonical bodies/wires.
- `receive(mut coordinator,wire)`: invokes the prior strict original
  relay response verifier, including exact requested ID/route, body
  root and fixed nonce PoW; also retains the underlying canonical body
  and wire and checks SHA-256/count/root linkage. No exposure of the
  staged header as current scheduler row, no claim of body isolation.
- `expand(mut coordinator,expanded_bundle,expanded_inputs,
  independently_expected_pin,next_route)`: apply strict staged reply
  source rebind. The externally supplied expected expanded pin must be
  authenticated independently; it is not an issuer signature or
  permission. Prepare the new sealed pipeline and migrate old and
  newly received body bytes by **stable block ID**, not old row ordinal.
  Rerun real body isolation, ensure old outcomes did not change, and
  replace the coordinator only after the complete migration. Previously
  bound old-root bodies cannot silently become another source. Failed
  updated pin/route or body migration leaves the prior coordinator.
  Previous window/pruning authority is not carried or fabricated.
- `summary`, `report`, `row_for_id`, `outstanding`, `prepare_write`
  give bounded evidence and explicit missing barriers. Every current
  write result remains WriteBlocked. Wire requests are dry-run evidence
  only; this package has no network send path.

## Actual producer evidence

`join(coordinator)` only consumes exact isolated canonical bodies
projected from the actual opaque Pipeline. The underlying current
transaction adapter is restricted to the original immutable 251-header
pin, not arbitrary newly expanded pools. It independently rechecks
canonical body isolation, actual transaction identifiers and full
hashes. The coordinator then checks every input requirement in row,
transaction, and input order against the pipeline's independently
parsed exact outpoint, spender ID and full transaction hash. Count
and authority flags must agree; no supplied receipt or free-standing
user boolean elevates a candidate.

`joined_summary` reports the exact source/body-identity/requirements
pins, body scope, producer/missing/outstanding counts. `requirements`
and `missing_requirements` expose individual and grouped unresolved
outpoints for a separate genuine dependency-recovery process.
`diagnose(joined,row,ordinal)` reruns the genuine transaction evidence
adapter; compares actual header's declared accepted-past root, IDs,
hashes, individual needs, and signature producer occurrences. It
keeps the separate selected-parent header/root/sequence declaration
untrusted. Each result includes the independent Pipeline WriteBlocked
result. Even a fully matching signature and exact fee/mass calculation
does not prove that an output exists in the candidate's accepted-past
state, is unspent, mature, or approved by contextual consensus.

Actual known-answer subset: exact **251** original
current TN10 non-skip fixed-proof headers, with 14 complete isolated body
rows (0,1,2,6,7,8,21,26,27,30,37,62,65,99). 43 transactions,
29 ordinary, 381 exact input references, 12 observed-ancestor
producer references and 369 unresolved occurrences / 321 unique missing
outpoints. These contain all 12 genuine original signature-context
successes in the prior full 237-body supported corpus; four occurrences
of one two-input transaction and one occurrence of another (five
complete diagnostic occurrences, not five distinct accepted spends).
All five fee values are 317600 sompi; storage mass 631 (rows
26/27/30/37), 319 (row65); two other transactions have valid observed
single-input signature context but unresolved other inputs (rows62,
99). The own accepted-past root for each complete diagnostic is compared
to the original, and the separate conditional selected-parent root is
retained. Source receipt pins bind exactly this subset, not the full
237-body counts. The other 223 supported bodies may be audited
separately in the prior adapter; 14 unsupported covenant-body
projections are not represented as isolated current bodies.

## Evidence-only storage

`catalog_candidates(coordinator,rows,include_pending)` constructs
actual opaque candidate objects via the existing candidate storage
library's sealed Pipeline and Session adapters. Never serialize
caller-supplied authority. The catalog keeps immutable evidence,
including original routed response wire/digest before rebind;
after independent expansion, new candidate items are separately
source-pin/ordinal bound. Existing candidate catalog `initial`,
`prepare`, `initialize`, `commit`, `audit`, and `reopen` provide
the independently verified durable metadata/evidence path.
Unbound audit, stale source or row, or mismatched expected candidate
set cannot supply a gate result; `catalog_gate` requires an exact
independently rebound View and current Pipeline, and returns only
WriteBlocked with required accepted-past and durable authority.
The manifest's Fs capability is needed for the dependency/test
integration; coordinator code itself does not write any disk file.
There is no current active UTXO writer.

Native scenario: actual original row8-only pool, known exact body
isolated; actual strict requested row7 routed response staged,
pre-rebind catalog initialized with both immutable old source and
routed provenance. Wrong expected pin rejected atomically. Independently
pinned [7,8] pool rebind shifts original row8 from local index0 to1
while retaining exact body digest and full transaction hashes.
Original row7 source is now locally index0; body isolation now
performed. Reopen old view cannot claim current ordinal/source;
commit additional two new-pool evidence objects and reopen with all four
exact independently constructed objects. Both current candidates still
explicitly block state write, revision1 catalog has three isolated
body objects plus one routed provenance object (not four distinct block
IDs). Actual next row6 response route401 stages without being revealed.
No peer transmission, signing, keys, token transfer, mining, or nonce
search was performed.

## Reproduction

`python3 generate.py --check` verifies the compact fixture manifest
against prior immutable source, actual header preimages and byte
identities, transaction independent known-answer receipt and prior
exact original relay wire fixture SHA. `test.sh` creates only an
isolated temporary workspace (large generated Blood fixtures are
not duplicated in this package), imports prior source-only packages
including byte-checked shared dependencies, checks/lints, runs the
small actual VM case and complete native cases (dev and release).
Requires the pinned compiler and previously staged native Clang19
toolchain. No network required. Set TMPDIR to disk-backed scratch.

For a fresh public checkout, restore the exact compressed public test
fixtures before regenerating or running dependent tests:

```sh
python3 blood-port/tn10-transaction-evidence/materialize.py
python3 blood-port/historical-indexed-state-replay/materialize.py
```

Materialization checks the pinned hashes and preserves matching files.
