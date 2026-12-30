# BK-GROK-024-R2 selection metadata

Pure in-memory plan for the frozen R2 head `fb69b9decab53c26190acd6d3222339047027ce5`. This directory's `stage.py` is not edited. `stage_leaf_v1.py` does not read files, stage, unpack, or search.

`reconcile` checks a prior 67-path map, replaces `workspace.blood` `7ef71e75b178ff8a8975d7e3e475adebc639614d73b47879845a5bed302be101` with `2b8bf8254ed556b5d6bc7bae12c22c1e6f8009e8eef9a00fcab7b7832c3fb901`, and adds four `rpc/` paths plus two `leaf/` paths. Duplicates, extra paths, and pin mismatches fail closed. The result is 73 rows: 68 direct file rows, 3 prospective rows, 1 literal row, and 1 generated HOLD.

File readiness is not performed. The 68 direct paths and 3 prospective paths are names and pins only.

`bundle/package.blood` is the known one-line package literal from `tn10-mempool-readonly-rpc/stage_archive.py`, not a checked-in file.

`mempool/archived_seed_tests.blood` pin `eb163e4f7fa9df30fde524dd288ff2244684ee1cfe998d540934b9c4b560b992` has no designated output file. The generator input named by the old stage is `mempool-validation/native-full-tests.blood.native` pin `fb287a23c881ee032f3555dad0891ae82562e836c3d09e1f835a02177d38da68`. That checkpoint was not unpacked. This row stays HOLD.

`open_promotion` is public and `PromotionSession` fields are private. The existing archive call needs `ab688` and `seed688`, which are not in checked-in blood. No positive fixture is proposed.

PR 191 is not changed by this metadata.
