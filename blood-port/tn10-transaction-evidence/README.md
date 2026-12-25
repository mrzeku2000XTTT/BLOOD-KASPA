# Current public TN10 transaction evidence and missing-state admission gate

**Package:** `kaspa_tn10_transaction_evidence`, namespace
`kaspa.tn10_tx_evidence`. Blood 0.0.22, pinned Rusty Kaspa v2.3.0
commit 2607c4629fe3eddad4e957247c6955358fc96e04. Offline evidence from an
already authorized local public TN10 batch. No new external requests,
private wallet records, private keys, new signing, funds movement, or
broadcast. Does **not** create an admitted transaction or claim node sync.

## Actual source and exact body scope

Immutable original public batch SHA256
`e04a16f1c021b0aea8b1fb1935755080934c8472da41fb7ec081b44e089b364e`
matches the source of the prior
`tn10-header-bundle-context/public-header-bundle.json.gz` header-only
projection. That projection SHA256
`6b31af1832280d1e4c849e82da480234a4e8ad06e4b4563e7de1e95b3ea598ac`;
exact ordered header bundle commitment
`f6ece4c1bf1b9c121d7390515d771ac7d1215948fc8cb8f5697f0d5f1d60cfa1`.
The imported source is a **prior authorized public projection**, not a fresh
live source observation or independently re-established capture endpoint/time.

Complete raw structural scan: 251 headers and 680 transaction occurrences,
429 ordinary, 2,140 input occurrences. Raw observed previous-output references
29, missing producer references 2,111 (1,822 unique). This is structural REST
data only, before exact body support.

Exactly 237 captured block bodies, 576 original transaction occurrences, and
339 ordinary transaction occurrences reproduce every declared full transaction
hash, independent transaction ID, and header hash-Merkle commitment using
supported canonical full preimages. Fourteen bodies containing unsupported
covenant projections, 104 original transaction occurrences, are excluded as
whole bodies. No repairing, inventing mass, or treating a complete block's
partial transaction projection as its original commitment. Their raw status
and count are explicitly recorded in the source projection.

In the exact-body subset:
- 1,783 ordinary input occurrences, including 12 actual produced-output
  input occurrences with exact original producer body and a strict observed
  ancestor relation.
- 1,771 missing producer occurrences, **1,517 unique exact outpoints**,
  with every original consumer block row, tx ordinal, input ordinal, tx ID
  and full hash. No unresolved ancestry among the 12 found producers in this
  exact full subset. No distinct conflicting spender transaction IDs for the
  same outpoint in these exact bodies; repeated identical transaction
  occurrences across DAG siblings are not double spends or evidence of
  actual acceptance.
- `body_identity_pin`: SHA-256 domain KBTN10BODY1, count, ordered
  (row, ordinal, tx ID, full hash) for all 576:
  `f6acf01bd33a5f33a1a2686db49e57527dd28c3dbbc72cefb4510c6209c5c788`.
- `requirements_pin`: SHA-256 domain KBTN10TX1, count, ordered original
  consumer/outpoint/status/source occurrence rows:
  `d786770dea03dc361443a1acf576941240b7922ce2f268304304fc5b4a7e1cb1`.

Native proof opens the actual 251-header opaque fixed-original-nonce
declared-target PoW bundle, confirms its exact immutable pin, binds the
237 complete canonical bodies to their exact header preimages and root,
then computes the same identity and requirement pins independently in Blood.
It deliberately does not infer the missing expected-target/history/pruning
authority from measured declared-target PoW.

## Genuine current multi-input signatures, with actual produced outputs

All **12** captured known-input original Schnorr signatures pass. The actual
standard v0 native P2PK witness contexts include five fully populated
two-input transaction occurrences (two distinct genuine signed transaction
IDs), beyond the single-input limits of the older Go-reference spending
corpora.

| Captured consumer rows | Original producer rows and ordinals | Distinct original | Fee from actual produced outputs | Context storage mass / declared |
| --- | --- | --- | ---: | ---: |
| 26, 27, 30, 37 (ordinary ordinal 1 each) | row 21 ordinals 2 and 1 | tx ID starts 7fe6fb5d79c8 | 317600 sompi | 631 / 631 |
| 65 (ordinary ordinal 1) | row 62 ordinals 2 and 1 | tx ID starts 15a35fde7d1f | 317600 sompi | 319 / 319 |

The first signed transaction spends actual previous-output values
23,980,410,773 and 3,632,299,204 sompi; the second 23,670,623,141 and
2,075,577,388 sompi. These are exact public original produced-output
amounts/scripts bound to source tx ID/full hash and body Merkle, not guessed
state or newly generated witness. For fully populated inputs the independent
v0 ALL digest and existing general signature-hash Blood implementation
agree for both signatures, and the existing storage mass calculation with
pinned current parameter 10^12 exactly matches both declared commitments.

Two other known-input original signatures pass within partially populated
transactions: captured row 62 ordinal 2 input 0 (88 inputs total, known
source row 26 ordinal 1), and row 99 ordinal 1 input 0 (known source row 65
ordinal 1). For these, the specialized v0 ALL digest computes all other
input contributions directly from their actual immutable outpoints,
sequences, and sigop commitments, and uses **only the target actual
produced-output** script/value. It never invents UTXO amount/script/state
for missing other inputs. Transaction total fee or storage mass is not
computed when any other producer is missing. Native checks the genuine
original signature; the partial transactions still await producer and
accepted-past state.

## Explicit authority boundary

A produced output with exact cryptographic producer body/ID proof and
observed strict ancestry is **not** automatically an authenticated UTXO
membership witness. The DAG may have a different accepted-past source order,
conflicting state, or unaccepted/spent outputs. We have not obtained the
actual complete root-matched accepted-past UTXO state or authenticated
accepting DAA for these consumers, maturity, full relative sequence context,
or historical header admission/PMT/pruning authority.

`SignatureProof` therefore records `produced_output_verified=true`,
`observed_strict_ancestor=true`, but
`unspent_membership_verified=false`, `accepting_daa_available=false`.
`TxReport` explicitly includes the original consumer's declared
accepted-past UTXO root and header DAA, all actual input requirements and
signature/economic evidence. For a complete signature/economic positive,
gate remains `AwaitingAuthenticatedAcceptedPast`. For a partial transaction
gate remains `AwaitingProducerOutputs`. All reports retain
`authenticated_prestate_available=false`,
`coinbase_maturity_verified=false`, `sequence_context_verified=false`,
`historical_context_authenticated=false`, and
`live_admission_allowed=false`. There is no Accepted status, trust flag
setter, spend update, or network send path. Completing this work requires
actual authorized accepted-past membership/complete state evidence and
separate authenticated header/window/consensus authority.

## API

- `open_capture(VerifiedBundle, headers:[kaspa.tn10_bundle.Input], bodies:[Body])`
  returns opaque Capture only for the pinned full 251-header bundle.
  `Body{row,header,body}` can be supplied from the exact
  `tn10_node_pipeline.canonical_body` adapter. A nonempty bounded subset is
  allowed; absent producers mean absent from the supplied exact-body set,
  not absent from the network. Bound 251 bodies, 4 MiB canonical body +
  header bytes, 8,192 input refs. Refuse duplicate rows, mismatched
  headers/Merkle/unsupported bodies and inconsistent producer output keys.
- `summary`, `requirements`, `missing_requirements`, `body_identity_pin`,
  `requirements_pin`: exact native original body/predecessor needs.
- `verify_input(c,row,ordinal,input)` and `diagnose(c,row,ordinal)`:
  actual current v0 source-rooted producer/signature context **only**.
  The supported witness is native zero-gas/empty-payload v0 SIGHASH_ALL
  Schnorr P2PK, script version0 and canonical one push; unsupported other
  script/version/mode fails closed. No claims for covenant v1 bodies.
- Missing captured producer, past relation, UTXO membership, historical
  context and unsupported witness modes are distinct from a consensus
  transaction rejection. No invented negative accepted state.

## Reproduction

The canonical source projection `public-body-source.json` includes only
the exact 237 supported original canonical transaction bodies, original
row/block IDs, published-and-recomputed tx IDs/full hashes, and metadata
of the 14 excluded bodies. It is derived from the exact raw source SHA and
independent prior header projection by `generate_vectors.py --import-raw`
with the already authorized source path. A fresh offline source checkout
needs only this compact projection, not the raw larger capture. The
generator independently verifies canonical encodings, original IDs/hashes
and producer/digest/economic expectations; `--check` confirms byte-exact
reproduction. No private data or undeclared sources.

Run `./test.sh --native` with the verified Blood 0.0.22 compiler and
clang-19, workspace-backed TMPDIR. Final VM 7/7 (actual independent
two-input signature/digest known-answer tests, partial target digests and
mutation negatives), native 15/15 (the seven VM tests, seven additional
complete producer/spender body isolation and genuine signature tests, plus
one actual full 251-header/237-body end-to-end evidence proof with all 12
known-input signatures and requirements). Production check/lint clean;
one native fixture needless-clone style advice, no warning/error. The first
VM attempt at full source/consumer body+signature tests hit the 64 MiB
VM byte-work cap (7 refused, zero executed), preserved in
`vm-full-body-cap.log`; these expensive actual checks are native-only and
not counted as VM-passing. The lightweight VM actual original producer
preimages/digests are diagnostics, not authenticated body/UTXO admission.

For source-only distribution publish `checkpoints/` manifest and its three
ASCII gzip/base64 chunks (<512 KiB each), `materialize.py`, other source
and logs. Do not duplicate materialized large
`public-body-source.json`, `source-receipt.json`,
`native-full-tests.blood.native` files. Exact original SHA256s respectively:
`14ee3f2d5d64ebdab0d2a10c1ffc2b38e3eadcb6f1ed9f41e0c1b26e63cf3801`,
`c2b3ec3f8c4ff9859b320cc19c610d17fb1e5d5ac6795d50b709c58f16808dc8`,
`46ce6edbb674282304d843da706f44cfda36f85c57b13c62e71dd069a4074f7c`.
`python3 materialize.py` restores exact original paths, verifies all
chunks/compressed/original hashes, writes only absent allowlisted paths,
preserves matching bytes and refuses mismatches/symlinks. Isolated
materialization/pack/refusal tests are in `checkpoint-verification.log`.

Pinned upstream semantics:
<https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/hashing/sighash.rs>,
<https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/hashing/tx.rs>,
<https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/core/src/mass/mod.rs>.

### Explicit private-helper hardening

All nonpublic trust/diagnostic helpers now use explicit `priv fn` rather
than bare `fn` (public API unchanged). Hardened production source SHA256
`68e01ac374febcf623c6cf2dc5211f5577c87a098a636fe9177c3e30475bfc46`.
The independent caller test in `mempool-validation/test.sh --probe-visibility`
refused the qualified private body checker and sealed Capture field access.
Reran exact check/lint, VM7/7 and native15/15 on the hardened source;
`visibility-reverification.log`, original fixtures/checkpoints unchanged.
