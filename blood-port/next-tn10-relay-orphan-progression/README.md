# TN10 bounded relay and orphan-locator progression (recovered)

Exact original production SHA 8a324a741fb16fdd2e2d7530ad4e26fdf3abe5d6944c4faac56ee25128fbdbf9,
exact original VECTORS.json SHA dbf148a89d6901b75dbcfa2c3785bcac2933f8b30e6ccec93514b5443e47741c,
and exact 100 staged source pins SHA 5b056afd0dcc4314908c7743ccabe1dc39af54379934744602445c6560fb7b5b were recovered byte-for-byte.
Fresh restored actual compiler run: 27/27 Blood VM and 27/27 native,
check succeeds, one test-only unmarked Copy lint advice. Original
old receipt was lost; current VERIFICATION.recovery.json is fresh.

Pinned Rusty Kaspa v2.3.0 commit 2607c4629fe3eddad4e957247c6955358fc96e04.
38 exact vectors compiled with genuine pinned original protoc, 156
actual compiled upstream numeric IBD conditions + five original
status class checks. TN10 profile exact range=9, max orphan pool=1024.
The upstream relay flow skips locally known body; after real
MissingParents, further local conditions and failure of cheaper IBD
heuristic, asks same-route RequestBlockLocator46 for that hash, limit9,
receives field5 and reverse scans actual local has-body status.
This package accepts only diagnostic transcript, not request eligibility.

Concrete gain: existing pure locator receiver accepted an arbitrary
caller-supplied list of known bodies. The new integrated guard derives
known bodies **only** from actual prior opaque sealed genesis local
authority, rechecking exact local checkpoint/capture/genesis/proof summary
and status at every step. Exact prior official isolated configured-genesis
field2 responses route400/401 reproduced. Known-genesis explicit diagnostic
cannot request orphan locator. Archived full block C header/body/transaction
hash Merkle commitment is genuinely reverified through the existing Blood
decoder; INV14, request10, locator46/5 are reconstructed structural
diagnostic vectors using pinned original protobuf, not original public
peer captures. Fabricated peer locator claim of genesis is explicitly an
adversarial test; matching known local genesis is NOT ancestry
authentication. RangeResult.AuthenticatedGenesisWitness describes only
that exact actual known body in the untrusted list. Same route, target,
limit9, first hash, nonempty list, packet/record budgets, 120-second
per-step clock bounds, wrong phase/duplicate/refusal, no state promotion.
All request, MissingParents, orphan insertion, IBD trigger, current
admission, peer ancestry and sync flags are false.

Reproduce:
```
BLOOD_RESTORED_PORT_ROOT=<BLOOD-KASPA/blood-port> python3 vectors.py <pinned-reference> <Rust-1.95.0> --verify
BLOOD_RESTORED_PORT_ROOT=<BLOOD-KASPA/blood-port> python3 recovery_stage.py <empty-stage>
cd <empty-stage>
blood check orphan
blood lint orphan
blood test orphan --engine vm --timeout 180
blood test orphan --engine native --timeout 180
```
Check STAGE.json and actual regenerated source manifest. No public or
local peer connection in this package, no node writes, assets, signer,
funds, transactions, mining or mainnet.
