# Exact maximum-bound 32-header native runtime verification

Same previously verified unified Blood release, binary SHA
37025b27ee2da259b958f5e5ffce8e93bc672dcd8d852b7d37e8e56b832de232.
No node source modification/rebuild. New independent source-only
`tn10-public-capture32-adapter` generated public canonical header/body
and request/reply fixture files split into producer/consumer artefacts.
Explicit offline route metadata is reconstructed; not live packet capture.
Run `python3 verify.py /private/path/blood-tn10-unified /fresh/private/workspace`.

Actual native execution reached the existing bounds: initial 14 observed
headers, 18 independently pinned original response bodies, one exact
expansion to 32 visible headers, 64 candidate evidence entries. All 20
exact independent generation/catalog/checkpoint/closure/phase commitments
matched, 22 successful native subprocess commands and 4 fail-closed
byte-identical-file refusals. Actual 18 isolated bodies with 216 original
input references in the exact matched underlying phase receipts. Another
valid original canonical target31 body would require a 65th candidate
entry and was actually refused `ProgressBounds` before any disk mutation.
Wrong first requested dependency, premature expanded source, and an
additional reply with no available dependency also refuse unchanged.

Final actual:

- Reference cd2ae5a93e7bf1f3b4e23f98367bac60cc5d1115ce88538c6294150275b6b99f
- Generation 6c3bf9a54a4f312547850808dc7b2fe7e78a96b3aa9227b19ff59df9267c92c0
- Catalog 90d05c6acbdfec65b61ad8a3f91f7d6b39053fb605314510cf9c1a04216da347
- Checkpoint af6faa5f4138e36dcc07f90ced7958cee4b4dd9a48a74cb9ade084a296b10275
- Phase 3dcf044a2516bf0fbd85a9fb6cc4e619865a74a3c6706ff54930a1bfd8c7738d

Five true uncaptured external direct predecessor IDs remain explicit;
zero current authenticated context, admitted blocks, active UTXO or
live-route permission. Underlying existing limits are genuine tested
bounds, not full-sync claims. Source identity cannot be replaced by a
caller asserted status. Machine receipt `VERIFICATION.json`.
