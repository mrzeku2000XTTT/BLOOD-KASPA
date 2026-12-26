# Critical scope correction: received compact proof is not a full local archival projection

**The original compact pruning proof p402→p602 is inferior under the pinned Rust MLS comparison. It must not be adopted.** A favorable result from a larger, complete genesis-rooted archive projection is a different calculation and must never override compact proof comparison.

This additive package leaves prior exact source pins intact, but explicitly narrows the interpretation of archive-authenticated-pruning-transition and archive-pruning-lineage-durable: their positive result represents an archive-only lineage/report derived from independently available original full retained history, not network proof adoption or compact proof superiority. Their opaque archival Head and disk selection marker may not confer live or current consensus authority, trusted block status, pruning import, or compact proof validity.

## Evidence and exact independent result

The newly compiled-original Rusty Kaspa pruning-proof-rust-reference-differential/VERIFICATION.json (SHA-256 ce4d021676f7f8e19320abb371270ea5025737f78009b927baaac12232856995) compares all 13 original compact proof builders; comparison output SHA-256 e432c9fbcf05570a39060206c569ee8ce8a248da3b6c0c206bfa1910013cf1e1. The exact p402 and p602 compact descriptors are verified separately against independently canonical source and those original compiled results. Their ordered geometry is not the full local projection's geometry.

| Scope | First qualifying level | Common row | Defender period | Challenger period | Defender delta | Challenger delta | Defender total | Challenger total | Result |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **Actual compact p402→p602** | 1 | 370 | 147,776,578 | 120,612,548 | 419,080 | 8,417,186 | **148,195,658** | **129,029,734** | InsufficientBlueWork, refuse |
| Compact reverse p602→p402 | 1 | 393 | 120,612,548 | 147,776,578 | 7,998,106 | 0 | 128,610,654 | 147,776,578 | Superior arithmetic only, no adoption |
| Complete independently retained local archive p402→p602 | 0 | 402 | 147,776,578 | 120,612,548 | 0 | 74,674,964 | 147,776,578 | 195,287,512 | Favorable local projection only |

Both compact same-point ties also refuse. All six 192-bit compact work values plus qualifying level/common row, forward/reverse and both ties are checked against the original Rust receipt. The archive Custom450 uses skip-PoW and separate 255-level proof scope, never current TN10. The original compact p402 payload was reconstructed independently and checked (not an observed historical transfer); p602 compact response bytes really were captured in the prior 263-event **isolated local native** transport, not a historical network capture.

## Type and evidence separation

- review_compact(data, defender, challenger) -> CompactDecision requires exact independently pinned original source and prior exact archive fixture bytes. It extracts all 256 compact response frames for p402 and p602, reconsumes both through strict archive compact wire receiving (actual p602 bytes, canonical regenerated p402), checks exact roster, descriptor, canonical encoding, wire pin and weighted compact geometry. The sealed compact comparison uses the same compiled-original-checked algorithm, not modified full-wire geometry. request_compact_adoption returns InsufficientBlueWork, request_current_adoption always refuses. Neither CompactDecision, its public diagnostic report, nor raw compact wire can confer authority to mutate any head/state.
- review_local_projection(data, dctx, cctx, defender, challenger) -> LocalProjectionReview is a separate diagnostic call. It requires full independently pinned original 3,056-header archive, prior original 1,200-header work/history authority, earlier exact original p402 predecessor, actual p602 captured responses, snapshot and SMT/UTXO evidence, and recomputes the previous locally derived full-original-history comparison. It checks the original archival transition result only. It does **not** return a Head/Transition capability or authorize a mutable consensus point. local_projection_compact_adoption explicitly refuses and local_projection_current_adoption always refuses. Local favorable evidence does not supersede compact MLS, and cannot be typed as CompactDecision.
- Previously frozen archive-pruning-lineage-durable is metadata-only local full-projection evidence. It requires exact prior original authority on every restart and cannot be created from just this compact receipt or actual wire. Its old favorable archival transition remains independent local historical knowledge, not evidence that the compact proof would pass Rust. Existing prior source and receipts are unchanged; this guard provides the mandatory distinction. No production consensus writer, live current proof, body status, external peer, mining or funds.

Native negatives include changed capture, swapped evidence, missing source/challenger, missing local authoritative context/snapshot, compact rejection before and after local favorable projection, and explicit refusal of both attempted current adoption paths. External compile probes reject forged receipts/reading private fields and cross-type substitution.

## Strict reproduction

Source-only package adds the frozen compiled-original-checked compact comparator in an isolated staging workspace. No prior source edits or additional full body replay. Use Blood0.0.22, verified Clang19, workspace TMPDIR and original source materialized if clean checkout.

    python ../archive-continuous-pruning-full/materialize.py
    python verify.py --blood /verified/blood --receipt /scratch/compact-guard-verification.json

Optional --transition-input /scratch/exact-prior-transition-inputs consumes the exact five SHA-pinned previous input files, otherwise calls the prior independently verified generator; --multi-input can reuse earlier exact native multi-point fixture context. The source ledger also checks the complete frozen prior transition, durable lineage, and compiled-original Rust reference package before staging. No external network.
