# Post-body generation boundary: cloud-reset reconstruction

The target remains an independently interoperable Blood implementation of Kaspa Testnet 10. The present gate is strictly a **read-only diagnostic**. It never writes, admits, authenticates actual orphan revalidation, accepts a peer's snapshot, or claims current history/synchronization. Source-only captured headers and isolated bodies are not current authority.

The original gate and package were recovered byte-for-byte:
- gate.blood SHA256 173942feb4fdce4d9a9a6210f3b3a92477340d656e27b2e4194c89b4405d3601
- package.blood SHA256 7dc6f98d04271f35b3109434c1212531849d593febeef523a23da83ad2f0f237

The original full source witness, driver, tests, package overlay, and native executable were lost to a cloud reset. The accompanying command, fixture generator and fresh verifier were reconstructed separately and are **not** asserted byte-identical to the lost originals. They must pass fresh native verification before being considered integrated. The previously measured native executable SHA was 9239a75c48e258197b387f0a14f79c24f40346e5f7ab12ab9d4f0194f3ea3f76. Its historical observed result was 20/20 diagnostic subprocesses, 70 latest + 29 older files untouched. This narrative is not a substitute for a fresh receipt.

Fresh offline reconstruction recovered the exact canonical archived source roster SHA 77c9dea3264201dfcaab2ca7532365b5a3dea0c1144906b496657d9ef4bad534, and independently reconstructed the original expected structural transcript SHA 9e387fbb954c75f6d186a7d31336ab9929c65a534c2a56ae3383743b43256775 from the following source-bound fixture bytes:
- Header range/antipast: 14,511 bytes SHA 93820d465b0591413d3631722550e298be213dc372cc473e8f32a55018e1b146.
- Sink body pass: 9,897 bytes SHA 760752ca8355bbe47cb7963801766aef32aa3964ec074dc2755dc29390878b93.
- Relay body pass: 13,577 bytes SHA a9ea5e8251e3afa9e7f7d443763a566b0af0130f090d3e86b3c947f1918649db.
- Illustrative externally reported orphan outcomes: 76 bytes SHA 076b2dc436c9cb3045357b5392af72d82ea09e1933efcfaa69988a22a73184ee.

Original exact observed source rows 11..18 and 21, 3 isolated bodies, 150 unresolved accepted-past references. Six read-only reopenings delimit before/after sink, relay and orphan reports; a final reopen checks completeness. The four-frame marker journal is separately recomputed and cold re-read. It has **diagnostic-only** row key 28,1, no native current consensus state. Expected historical diagnostic checkpoint (234 bytes) and WAL (5,624 bytes) and independent image pins are recorded as expected input assertions in verify.py. The serialized prefix, torn frame, wrong source, wrong generation and wrong but valid report cases cannot create a receipt.

The shared runtime is recovered from the previously durable user branch and composed once by the runtime worker. The postbody flow is recovered exactly independently. Run the fresh verifier against the shared recovered native binary and genuine regenerated capture24 (70 files) plus earlier coherent capture (29 files), on fresh private disposable copies; do not write/restart live state or create an independent public connection.

Example:
`python verify.py NATIVE_BINARY HYDRATED_SOURCE CAPTURE24_DIR OLDER_DIR NEW-RECEIPT.json --protoc PATH`

No claim that either the history or current node acceptance is complete.

## Fresh recovery verification result

The reconstructed command source `c80bc32a42e87af575423b462260a81d4beb8772abf44aceb7c9fa4ac80ae8df` passed the shared fresh native check and lint. The rebuilt combined release executable SHA256 `a32b82fc09998000516d865af5e9e9ce3f9ca096e2559fff03881e2bc082682f` passed **20/20** fresh generation-gate subprocesses on the regenerated exact 70-file current capture and coherent 29-file earlier capture. All 99 original and independent private-copy state-file digests remained unchanged after every gate and supporting native query.

The independent reference recomputed all previous expected batch and requirements pins, the full configured-genesis stamp, transcript, the exact checkpoint, all four encoded frames and complete final image. The original historical exact hashes and counts all matched. This is documented by the **new** `VERIFICATION-RECOVERED.json` (SHA256 `0fdeaebc67022d408ef773f65134e03b9e7b87076773310c38c4ff5e28596614`), not a reconstruction of the lost receipt. All seven wrong-generation positions failed with their precise before/after or completion refusal. Partial/torn/corrupt/wrong-transcript WAL and wrong body/pin controls all refused as expected. The result is still diagnostic only, with current-history admission, actual orphan execution, UTXO-snapshot import, state writes, and full synchronization all forbidden.
