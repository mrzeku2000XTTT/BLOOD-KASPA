# BK003: explicit `Copy` on the existing provider progress record

Architect review base: PR #138 head `f3b518704040b3d39186b95d516c84cee08e4cb2`; review comments `8138905573` and `8138937488`. The already-published 31-file BK003 package is preserved byte-for-byte. No original historical verification record was rewritten or promoted.

## Scope

The only actual staged production source change is the addition of `@derive(Copy)` immediately before private `OnDemandProgress` in `smt-live-client/peer_service.blood`. No fields, logic, limits, accepted identities, public source guards, proof validation, storage or runtime paths change. The legacy provider patch is not replaced in this review package. The complete corrected patch `provider-copy.patch` differs from it by that exact added line and the corresponding unified-diff hunk length (71 to 72). All 384 other provider-stage files, all 390 receiver-stage files, all 391 QA-stage files and all 15 pure-component files are byte-identical to the original.

This is the restricted existing received-version read-only archive lab, not general Kaspa handshake parity. It accepts the two configured synthetic readers using protocol 10 or 11; protocol 12 remains explicitly refused. In the pinned Rust reference, a peer advertises its own supported protocol version 11 rather than choosing its outbound Version from the received Version. No claim of general handshake parity follows from this lab, and no live network discovery, synchronization, chain authority or real funds are involved.

## Fresh executed evidence

Rebuilt all four Blood-native release executables from independently recreated pinned source and fresh compiler DBs using Blood 0.0.22 and LLVM/Clang 19.1.7. Provider typecheck passed, provider lint now reports **0 findings**, while the unchanged requester graph retains its three original manual-for-else advisories. Combined requester + QA checks passed; requester VM/native 1/1 each; wire component VM/native 8/8 each, no failures, skips or refusals. Server release retained the earlier LLVM loop-unroll advisory. Fresh producer, requester and negative binaries are byte-identical to the old independent build; the new server binary differs as observed. Exact actual hashes and sizes, source ledgers and compiler log digests are in NATIVE-COPY-BUILD-VERIFICATION.json.

Executed the original published 13-connection harness in a fresh isolated user/network/PID namespace using exact existing archival fixture bytes, all eleven fixture SHA-256/length pins and original 22,321,689-byte historical source receipt verified. The run exited 0 with six full positive exchanges, seven pre-archive refusals, original 459 provider events, and true two-reader overlap. Each positive checked 146 exact original archive application frames (112 headers, five ACKs, 108 bodies), total 876. All 43 physical retained proof/state files remained unchanged; invalid handshakes produced no archive frames. The original ABI/resource/correctness constraints remain intentionally scoped. No raw packet captures, execution logs, actual process IDs, runtime files, keys or binaries are included.

## Reproduce

Use the original 31-file package and exact source recovery described in its README (`bda343b8aff0240ca8945ed540eaceb6bd1d2868`, original Rust v2.3.0 `2607c4629fe3eddad4e957247c6955358fc96e04`, PR #119). From a fresh disposable local root, execute:

```sh
python3 -B stage_copy_fix.py --original-package "$ORIGINAL_PACKAGE" --recovered "$RECOVERY_ROOT" --out "$WORK"
```

The helper runs the original unchanged stage checker before applying this correction, verifies the new and previous pins, independently replays the full corrected patch without fuzz, validates all source maps, and checks that original critical receipts are unchanged. It performs only source staging. Then repeat the exact original README native build/check and isolated socket test instructions with `$WORK/native` and separate fresh compiler DBs. Keep all raw captures local. The logical source-delta manifest `SOURCE-COPY-DELTA.json` follows the original audit schema whose key `provider.patch` means the corrected full patch `provider-copy.patch` in this review directory. Old receipts remain original, and new evidence was verified by the original read-only audit_actual.py with the new source/actual build identities; its sanitized result is ACTUAL-COPY-AUDIT.json. An independent worker separately compared the fresh native run to the old published reference/case projections and process-local logs; its compact receipts are INDEPENDENT-COPY-AUDIT.json and INDEPENDENT-COPY-SUPPLEMENT.json. These are two read-only audits of the same execution, not additional socket cases.

This is a separate review correction with no merge, score increase, or additional protocol test credit.
