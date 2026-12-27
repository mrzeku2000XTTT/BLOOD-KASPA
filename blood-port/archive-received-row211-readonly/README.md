# Read-only archived row-211 GHOSTDAG + pruning-depth bridge

The received-stream owner now keeps the opaque GHOSTDAG result for the first newly received historical row. A **read-only** entry can join it with the depth observation derived for the same source, header, processing point and archive. The ordinary writer path is unchanged. This does not implement header admission, public synchronization, a physical full GHOSTDAG database, or current network authority.

## What actually ran

- The frozen coordinated proposal and all 13 filed digests were verified. Its original join tried moving two read-borrowed parameters into the result; Blood rejected this in package lint. The final overlay clones the two **already sealed** handles. Do not use the original source-only proposal alone.
- Blood 0.0.22 checked the whole legacy live-client and the independent row-entry driver. Scaled package lint retains a pre-existing unmarked-Copy advisory; complete and live-client lint reported zero findings. One original small VM refusal regression passed (not a full row-211 replay in the VM).
- Fresh native release driver replayed all 456 frames from the earlier recorded native IBD capture. Every outgoing request's bytes and direction matched; genuine input digests were pinned. The driver opens an existing durable proof view read-only, binds the complete stream, refuses a mismatched source, and checks row 211 twice. 79 grouped assertions compare the original DAA score, bits, 32 difficulty and 20 median-time samples, full sparse GHOSTDAG, applicable-depth flags and identities. The independent joined pin is 667801d93cfca20f50c70411a834baa95078cdb253a8a53e255ba8001b18312a. Fresh-build SHA and exact results are in NATIVE-REVIEW.json. No byte-identical binary rebuild across machines is asserted.
- Six separate subprocesses correctly refused wrong scope, surplus arguments, absent proof, wrong local bodies, wrong metadata and wrong wire capture. Old depth JSON matched the original receipt. All 43 prior proof and state files and the six input byte sequences stayed unchanged. The run used a fresh isolated namespace with no network activity.
- Seven external compiler probes refused construction, field access or passing a report as a typed handle for the intended reasons, and one legitimate public accessor typechecked. See PRIVACY-REVIEW.json.
- The fixture is original historical Custom450 **skip-proof-of-work** data; complete reconstructed GHOSTDAG/DAA/PMT for this archive is not authentication of current TN10 state. The ten missing physical/authority prerequisites remain explicitly reported. No production database writes, raw captures, credentials or current-chain authority are included. No additional wire session was performed for this review.

## Reproduce in isolated scratch

Use a hydrated BLOOD-KASPA checkout with its prior verified archive-live-contextual-depth sources and local actual capture, plus a compatible installed Blood 0.0.22 release toolchain. An already completed read-only archival proof prefix and five original fixture inputs from that prior owner's run are required. Do not use a production database. RAW-CAPTURE and PROOF-PREFIX below are supplied by existing archived source/owner; no fetching public peers. The harness only reads this data and verifies each digest.

```sh
export BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 PYTHONDONTWRITEBYTECODE=1
# HERE=absolute path to this package; PORT=.../blood-port; RUN=new empty scratch
python "$PORT/archive-live-contextual-depth/stage.py" --stage "$RUN/src" --network-stage "$RUN/net-source"
python "$HERE/prepare.py" "$PORT" "$RUN/src" "$RUN/whole-private.bin"
( cd "$RUN/src" && blood --db "$RUN/cache" check independent211 && blood --db "$RUN/cache" build row211.verify.main --release -o "$RUN/row211" )
# INPUTS contains archive.bin, plan.bin, headers.bin, metadata.bin, local-complement.bin
unshare --user --map-root-user --net --pid --fork --kill-child=KILL python "$HERE/run_independent.py" "$RUN/row211" "$INPUTS" "$RUN/whole-private.bin" "$PROOF_PREFIX" "$HERE/frozen-proposal/EXPECTED-JOIN.json" "$PORT/archive-live-contextual-depth/VERIFICATION.json" "$RUN/receipt.json"
python "$HERE/verify_privacy.py" "$RUN/src" "$RUN/cache" "$(command -v blood)" "$RUN/privacy.json"
```

The historical expected pins and original review notes are preserved unmodified under frozen-proposal; the final wrapper and native/VM distinctions above supersede its former uncompiled status. Missing physical records and consensus authorization are not replaced by a receipt or a public report.
