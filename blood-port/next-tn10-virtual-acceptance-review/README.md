# Virtual accepted-past order and current status evidence review

Pinned official Rusty Kaspa v2.3.0
`2607c4629fe3eddad4e957247c6955358fc96e04`.
This lane is a read-only, bounded integration of existing acceptance
proofs. It adds no wallet, consensus-state mutation, network transport,
mining, durable diff writes, or current acceptance authority. Three
separate stages keep historic evidence, pure projections, and current
source refusal distinct.

## Exact virtual forward ordering

`order.blood::project` is a **diagnostic projection** of the source
order already provided by a caller. It cannot produce any verified
state/authority receipt. It checks exact source IDs and canonical
accepted transaction ID/full-hash positions, unique accepted IDs,
one first selected-parent coinbase, strictly increasing ordinary
ordinals and complete selected-parent ordinary acceptances. It
preserves the upstream distinction between:
- selected parent's coinbase, applied before any ordinary source replay;
- selected parent's previously fully verified ordinary transactions,
  replayed with SkipScriptChecks only in the already-authorized
  consensus context;
- ordinary transactions from other ordered mergeset blocks, full
  checks required; their coinbase is not included;
- one composed pre-source view used by all ordinary transactions in
  that source, followed by ordered advancement of the diff for accepted
  transactions;
- source block DAA vs child POV DAA and the exact selected-parent
  sequence context; per-source and total fees and global ordinal.

The compiled oracle extracts the *actual* pinned
`VirtualStateProcessor::calculate_utxo_state` method body verbatim.
It supplies a bounded typed in-memory validation-result, UTXO-diff-view,
Ghostdag order, HeaderStore and reward adapter. The adapter returns
demonstrative already-checked/synthetic result lists in canonical
ordinal order; no real parallel worker scheduling, UTXO validation,
cryptographic MuHash, coinbase payload decoding or proof is claimed
from this oracle. Exact output includes selected parent's prepended
coinbase ordinal, source ordering, pre-source diff identity lists,
both DAA scores, Full vs SkipScriptChecks flag, selected-parent
context, each accepted source ordinal and ID, fee sums and cumulative
diff-ID order. Upstream consumes returned validated list order;
our strictly increasing ordinal/duplicate/unique-source checks are
additional conservative guards, not claims that the Rust method itself
performs those checks.

Compiled reference: 257 output lines across 53 scenarios. One scenario
is the genuine archived roster; the other 52 are clearly hypothetical
source permutations/decline masks or current captured multi-ordinary
transaction masks. The current A and B bodies share six original
ordinary transaction IDs; the test accepts only hypothetical
nonduplicate B ordinals after A and verifies a genuine overlapping ID
is explicitly refused if presented as accepted twice. All 53 plans
and eight conservative malformed/source/order/identity/duplicate
controls pass Blood VM and native, 2/2 tests each, check/lint clean.

## Actual rooted original archive proof (not TN10 authority)

`archive.blood::review_archive_691` consumes the existing exact
historical indexed replay. It verifies original Custom450 normalized
Devnet corpus profile (skip-PoW fixture, 1 BPS/K20/maturity 200/mass
parameter 10000), exact known original parent688 and child691, and
exact ordered merge source rows [688,690,687,689].
The actual native Blood historical replay starts from all 1,158
original prestate rows, root checks them, verifies original source
transaction witnesses through existing historical replay, computes
child state and verifies the actual child MuHash (1,164 UTXO records).
It uses the existing opaque ChildProof's source receipts, matching
each source's canonical body/ID/full hash and ordered ordinary
ordinal. Ordinary accepted diff additions and selected-parent coinbase
diff additions use the child's POV DAA, not the source's DAA. It
checks all original source roots via existing replay and independently
excludes the two own child transactions from accepted-past order
(one ordinary), retains original declared sequence roots without
claiming new sequence/SMT proof. This is not a new independent full
consensus validation; it reuses the repo's actual bounded rooted
historical script/state proof.

The accepted projection contains selected coinbase + four original
ordinary transaction IDs (fee 5 sompi). Child root:
`e43a9b9d0da32c5c445b8b22ff56647b021c179ce2f1b6dff974a3b4fa45a022`.
Plan digest:
`917044c893876e0bede5a54c4b4abdaa4a3429852f84b2c6080a3270a3b461cc`.
Archive binding:
`1cf2dc55f86fe90b15e86eb7be9cb651888196d870befc709f8170cd4904fb5e`.
Native 1/1 verified, check/lint clean, empty predecessor UTXO rows
refused. Archive receipt has no current-authority issuer. The full
rooted state stage is native only, not a VM verification claim.

## Current original TN10 source remains unqualified

`current.blood::review_current` joins the previous exact original
current24 VerifiedBundle, opaque body provenance receipt, opaque
candidate pipeline receipt and opaque status-transition receipt.
It requires exact source/generation and immutable previous
status/parent/body binding, all prior unknown status and blocked
authority flags. It independently checks each current candidate
header hash/declared PoW/own body root identity and binds exact
ordered own transaction IDs, full hashes and canonical SHA pins,
declared UTXO and sequence roots, conditional selected-parent hash
and that parent's declared commitments, conditional first-parent
match and strict-past difference membership only if the prior
bundle actually established it. Conditional membership is a set
diagnostic, not consensus mergeset processing order. C has conditional
selected parent A but unresolved complete mergeset membership; target23
has one conditional member (row22), which is missing a body in
this captured roster. No authenticated parent status/processing
pruning/complete DAA/PMT, accepted-past roster, or predecessor/
successor UTXO root is present. The candidate's own 23 transaction
IDs are **not** its accepted-past transactions. No diff can be
applied and no virtual qualification is permitted.

New immutable current refusal binding:
`6bc7fdbc5e122810513c1c0a7e84962ebdf98d4f6272011c9fc4005dd81cee9f`.
Native 1/1 verified, check/lint clean. Wrong binding and truncated
source rejected. This stage reconstitutes the prior exact recorded
join and status receipt from the unchanged original source and
reconstructed protocol envelopes. The earlier temporary preserved
body23/state files were lost in a workspace restart. This new
stage checks the expected original body23 bytes via its unchanged
public source and prior manifest, **not** a recovered live local
store. Earlier original native/source receipts were recovered
byte-for-byte; no new preserved-store observation is implied.
Current authority always refuses. Full current scope here is
native only. No synthetic archive profile was mixed into TN10.

## Reproduce

Source dependencies are the earlier published packages plus the two
recovered exact prior current24 modules, adjacent in blood-port.
Blood 0.0.22, Rust 1.95.0 and pinned Clang/LLD/protobuf available.

```sh
BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 \
python3 -B blood-port/next-tn10-virtual-acceptance-review/verify.py \
 --repo /path/to/BLOOD-KASPA/blood-port \
 --reference /path/to/pinned-rusty-kaspa \
 --hydrated /path/to/restored/blood-port \
 --rustc /path/to/rustc --part all
```
Individual order/archive/current stages reproduce using independent
temporary workspaces. Earlier helper fixture generation logs in the
current stage describe old ancillary fixtures, not newly executed
tests. No writes to shared repository, network peer, live chain, keys,
signer, funds or mining.
