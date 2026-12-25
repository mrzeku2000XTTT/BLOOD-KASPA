# External 24-header runtime verification of the unified native binary

This is an independent new fixture consumer, not new node software. The
actual previously linked `tn10-unified-native-node` binary is reused
unchanged (release SHA256
37025b27ee2da259b958f5e5ffce8e93bc672dcd8d852b7d37e8e56b832de232).
`python3 verify.py /private/path/blood-tn10-unified /fresh/private/workspace`
uses the separately generated public `tn10-public-capture24-adapter`
consumer roster/body and five producer relay response files. They are
derived from exact original public captured preimages; explicit offline
protobuf route metadata is reconstructed, **not** claimed live packet
capture. The source generator independently validates canonical bytes
and full/hash/root projection. No executable input or live network.

Actual independently SHA-pinned runtime header source extends from 19 to
24 visible headers, unknown external references not fabricated. True
observed predecessor response order is rows17 on806, 19 on807, 21 on808,
9 on804, 11 on805. All five staged before independent exact expansion
to 24 source headers. Existing Blood-native verifier checks fixed PoW,
canonical body root, strict route identity, actual dependency closure,
real durable state generation/candidate catalog, no current authority.

Actual native process verification **10 successful and 3 no-write
refusals**, each subprocess separately parses external roster and
source/proof. All 8 independent generation/catalog/checkpoint/multiroute
phase commitments MATCH, including six isolated canonical bodies and
49 durable candidate evidence entries. The exact matched underlying
phase commitments include 150 original input references.
Final:

- Source/reference 19c65ac72d3315d322f8900d7b04e527a4eabe5e582981f5b0e73e1c575a37e2
- Generation df5c3b9a607e034b99043092e793b56826d1d3fbacf7a3902f9cbfbabf06f33e
- Catalog a63a0ebd085bc2a7b6f89b9bddc0aa7c6e2680e5362ace43f870e072498ad22c
- Checkpoint ed478ca933b7a6b1daa91adfb53b375347618f46ff1f22d6ccf72207000cd6c8
- Closure 4a3642be86b4c902f4b0e4f693cf7fdc58340d32d11b0b442e4e6c084d7370b3
- Multiroute phase 868dbf781521be638db81ca1e5dc2e26e76b2601d67dde6cca6afa9346393268

Five true unavailable external direct parent IDs remain explicit, all
current historical/accepted state/active UTXO/transmission gates remain
false. Original earlier source code and executable untouched, not a
compiled static replay. Read-only status leaves every persisted file SHA
unchanged, as do deliberately wrong first reply, premature expansion and
reply after no available selected route. Machine receipt
`VERIFICATION.json` records these exact native results.
