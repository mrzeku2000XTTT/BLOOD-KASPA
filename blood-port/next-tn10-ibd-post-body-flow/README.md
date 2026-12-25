# TN10 post-body IBD completion review (verified recovery)

Original production `flow.blood` SHA-256 d88493190237034155bc2ec6525ceb42c0a2ef3ad4e506e52c9f51f27548f385 and package a50cfae5afc5461cf15cf182f2436b4846ec24c2ef169544f16312ad5cb73693 were byte-for-byte recovered after executor reset. The original receipt/tests were lost; this fresh suite was regenerated and actually re-executed on the restored pinned Blood compiler, both engines: **18/18 VM and 18/18 native release, zero lint findings.** 36 source-bound vectors, 56 staged source pins. The original tested source is unchanged.

Pinned official Rusty Kaspa v2.3.0 commit 2607c4629fe3eddad4e957247c6955358fc96e04. Recovery generator checks verified archive/body/header manifests and exact source branch call order: ordinary resumes trusted bodies, SMT, UTXO and headers; proof v11 verifies proof/trusted/header/pruning consistency and timestamp/point, commits staging before SMT and UTXO; catchup syncs headers, intrusive update, consistency then trusted bodies/SMT/UTXO. Each subsequently performs **two distinct local missing-body queries** (sink then relay even if equal), ordinary bounded body receipt binding, then queues/revalidates orphans and pairs ordered results without attributing orphan failure to the IBD peer.

This is a pure source-derived plan and structural observation only. Reported stable flags are not authenticated local readiness. Required SMT and UTXO observations must be opaque prior typed receipts bound to the same pruning point and UTXO commitment. Actual isolated configured-genesis SMT refusal cannot satisfy a required SMT review even with actual empty UTXO. Historical archive C header and complete body/parent A are reconstructed with pinned official protobuf; they are not newly captured P2P, authenticated current state, or local-authority chain. Body requests and responses must match the separate reported ordered raw header lists, exact hash, canonical header, Merkle root, ordinary route, captured time and query order. Duplicate body identity across passes, wrong scope, wrong route/mode/list/order/time, partial finish, invalid orphan result order all refuse. Empty equal-target queries still require both pass records. Outside-header-capture evidence stays explicitly counted and not promoted. All local missing index, actual orphan validation, independent adoption, state import, current completion and synced flags remain false.

Reproduce from existing read-only restored source tree:
```
python3 recovery_vectors.py --port-root <BLOOD-KASPA/blood-port> --upstream <pinned-reference> --verify
python3 recovery_stage.py --port-root <BLOOD-KASPA/blood-port> --stage <empty-temp-directory>
cd <empty-temp-directory>
BLOOD_OFFLINE=1 BLOOD_TOOLCHAIN_AUTO=0 BLOOD_NO_VERDICT_CACHE=1 blood check adapter
blood lint adapter
blood test adapter --engine vm -k pure --timeout 180
blood test adapter --engine native --release --timeout 180
```
See VERIFICATION.recovery.json and RECOVERED-STAGE.json for fresh exact receipts. No public peer access, wallet, mining, transaction, state import, or durable node state write.
