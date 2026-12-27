# Pure rootless capture-guard test library + separate disabled executable

**Source-only layout correction; no compiler or native/VM/test execution for this layout.** Prior isolated exact guard type-check PASS, actual lint reported 28 unwired_export only, no other diagnostic code, because prior package was a binary root with disabled main and pure helpers intentionally reached only by tests. The bundled Blood compiler guide explicitly documents this lint for binary packages, and previous pinned rootless standalone pow-validation package recorded lint0. This is a plausible clean architectural correction, not a claim new lint passes.

Exact prior actual lint receipt package manifest fea9213f7c591b2ce6e95b8a93b2f01b89bbb0c583eedafdb9fca392025e7a58. Prior 34-source map dd3c5161… and all guard/proof/locator/PoW/preflight logic unchanged except removal of disabled main from pure library. Corrected stage is **38 source files /131,095 bytes, ledger bdb8906cbb937e4d9c46f2dadb343504b0b752b6ea1c2469aca279c7375884f6**. Source plan verified reproducibly in memory; no stage created.

## Two intentionally independent workspace roots

- pure/workspace.blood contains rootless pure capture-guard library, prior six exact pure dependency package roots and separate rootless guardprivacy probe. Library package descriptor has no entry, no main, no capabilities. Pure guard token, fixture constructor, operation methods and all consensus authority fields remain private/false exactly. Only removed previous executable root line and updated its first test name/assertion; all 26 prior source test groups remain with same guard behavior. Explicit test blocks are the offline verification roots. Legitimate external positive uses only existing public pure locator decoder with typed empty vector. Other external private type/start/getter/same-spelling namespace and move probes remain exact; targets remapped under pure/ only.
- disabled/workspace.blood is independent, not a member nor nested beneath pure workspace. Single app package caps:[] deps:[], namespace kaspa.capturedisabled, exact previously unconditional main body returns3. No pure library import, test constructor, CLI flags, external peer, filesystem, network or ability to activate. Its separate unit test asserts constant refusal code; a future standalone native build/run must exit3 without output. Thus disabled product path remains deliberately unreachable from the pure test library and no production linter warning is hidden/suppressed.

Physical sibling workspace roots avoid global workspace discovery pulling a production binary root into the pure library lint lane inadvertently. Rootless exports remain pure evidence/codec helpers only; future actual owner must enforce private capability and explicit approval independently. No public guard constructor, no real peer activation, no current proof import.

## Final source and test pins

prepare_split.py verifies both prior frozen source/receipt manifests, exact typed-empty and external positive probe fixes, actual 28-warning receipt, bundled compiler guide (SHA f181572f1dbd43c7aa734e48e0eae61b7463980589b02747b0d43d8d3f3e59b5), previous pure pow lint verification (7107300c7f940e3ca2fb17d2c9ea7db2b185466c6eaa96c190379dece45e74de), exact old-source operations and three public prior fixture source pins via inherited map. It derives SPLIT-STAGE-PLAN.json; exact old files simply moved into pure/ except three explicitly changed library root/test files, and four standalone disabled files added. No old frozen package modified. PROBE-MATRIX.json source bodies byte-identical (only target path prefix changed). Runner generated deterministically from exact prior frozen capped runner, syntax/static check passed; no compiler invoked.

All 26 pure library groups, 12 selected small VM groups, 8 private probes, 1 disabled unit-test group (VM/native separately), standalone disabled native build+exit remain **UNRUN**. Genuine public header re-encodings remain synthetic locator/range groups with no complete current proof or real endpoint. No native capability, original full verifier, ordinary admission, status, database mutation or synchronization.

## Future serial run only after root authorization

The existing verified isolation pattern remains: single fresh kernel-hard256MiB nested tmpfs (stop220MiB), parent/source/shared read-only, real separate lo-only user/mount/net/PID namespace, shared disk>=1.15GiB, parent tmp free>2.6GiB, host memavailable>4.2GiB, no downloads or existing cache copying. Exact stage materialized only after authorization, one fresh cache used across both workspaces. Compiler versions -> library check/lint -> separate disabled check/lint -> private positive/negative probes -> 12 small library VM / disabled one VM -> all 26 library native / disabled one native -> standalone disabled executable build+actual exit3. Stop on first failure, no suppression, retry, escalation or alternate endpoint. Preserve honest log/receipt; no production root activated.

```sh
W="$PWD"; CAP="$(mktemp -d /tmp/tn10-guard-XXXXXX)"; OUTER="$(readlink /proc/self/ns/net)"
unshare --user --map-root-user --mount --net --pid --fork --kill-child=KILL \
 sh "$W/future-tn10-guard-split-library-08/package/launch_split.sh" "$W" "$CAP" "$OUTER" all 600
```

No run now. If the rootless library still reports unwired exports, stop and disclose exact findings rather than creating artificial production callers or bypassing lint. No real live approved endpoint or original proof validation exists in this layout.
