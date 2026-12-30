# BK-IVY-RECONCILE-006 — exact minimal source-only extraction, plan V2

Current main `fb8ce7d40367391934c8b81b61880b3acd3ef39d`; frozen prior
PR150 head `e3a81fdc9756d629ba0a93268de85302fe7bdc2d`; architect comment
8141811086. The unchanged three-file `workspace/` stage is a new isolated
source copy only. This revision proposes structured receipt formatting for
both existing test operations and binds the resource/isolation requirements
of the reviewed V2 guard. It adds no operation or source change. No compiler
or toolchain binary invocation, package download, socket, clock service,
runtime test or result. No edit to any prior PR source or receipt.

- Preserved V1 proposal `PROPOSED-ONE-SHOT-PLAN.md` SHA256
  `59e9c6169eac1f06f82884401b095cf645d4e5e65dc7108d9f6e4b0f3e1d08b2`.
- Stage manifest `STAGE-MANIFEST.json` SHA256
  `4e9763a02d5252152a06f4bb371ce964ccfa6a8972e654b24962c8a74ce4b995`.
- Required execution-guard design `harness-guard/QUALIFIED-ONE-SHOT-GUARD-v2.md`
  SHA256 `1622408a8653b19a9f7c0da4cecf837e43398ca673d3d300482d128e329d48cb`.
  This companion defines the exact toolchain closure, argv, environment,
  resource, process ownership, isolation, abort and sanitized receipt
  requirements. Neither document is an executable authorization.

Exactly three regular files, no changes, extras or alternate target:

| Relative to sealed workspace | SHA256 |
|---|---|
| `workspace.blood` | `b25db54d7d319e5719f58e98c4c4a5a73e8d0ebd67fa1ec2cbb80f254097f2da` |
| `deadline-model/package.blood` | `f5236f139b1909c285d88a382ac4c819f2ef03200a48fa983a5422f4839a6cea` |
| `deadline-model/deadline_numeric_model_tests.blood` | `638d50de85ec4ec61e90b355faf719a5083a28c070d80247f7fbe9b4da1970a6` |

Original 5,020-byte model exact Git blob
`0843f4618b6b6386a060906c6823f29b6a1e6a4a`, copied byte-identically from
frozen PR150. Workspace has one member `deadline-model`, Blood toolchain
0.0.22. Package `kaspa_archive_bk005_deadline_model`, source namespace
`kaspa.archive_bk005_deadline_model`, `caps: []`, no explicit dependencies;
only pure standard integer/Option/enum/min helpers. Static source review
does not establish any compiled/runtime observation.

The exact five frozen named groups (source assertion counts, not runtime
assertion receipts) are:

1. `BK005 MODEL exact global limit wins over healthy reader` — 6
2. `BK005 MODEL coincident global and slot expiry remains global` — 6
3. `BK005 MODEL minimum poll quantum and finite idle waiting` — 15
4. `BK005 MODEL final marker crossing never authorizes success` — 9
5. `BK005 MODEL bounded arithmetic at maximal elapsed observations` — 5

Total 41 assertions, all uncompiled/unrun. No independent real deadline
observation or whole provider integration claim.

## Proposed one-shot commands (NOT executed)

Proceed only on explicit architect approval of exact staged source,
tool/compiler dependency closure, precise launcher implementation and hash,
resource and isolation plan from the V2 guard. Independently verify the
exact three source files and approved read-only compiler/link/runtime
closure before any operation, including actual selected compiler/link
provenance during the approved attempt. No alternate inputs, dependencies,
install, toolchain refresh, fallback or source adjustment. A needed change
requires separate review and a new manifest, not a silent edit.

Use a fresh exclusive private run root and attempt marker, fresh sealed
read-only exact workspace copy, initially absent private database, and
allowlisted environment only. Workload must be unable to use sockets,
including local loopback, or read/write outside its permitted source,
toolchain, runtime and run-root paths. Before execution, verify actual
effective available memory ≥4 GiB and free scratch ≥2 GiB, separate from
the enforced workload limits: ≤2 CPU cores, ≤2 GiB total workload memory,
≤64 contained processes/threads, ≤128 FDs/process, ≤256 MiB generated
run-data filesystem, ≤64 MiB/generated file, ≤1 MiB each stdout and stderr,
≤60 CPU seconds and ≤90 wall seconds per operation, ≤240 seconds whole
attempt, one invocation at a time. Host timing is only an outer watchdog,
not model input. If exact closure, resources, isolation or owned process
cleanup cannot be enforced, refuse; no substitution or escalation.

From that fresh workspace root, with `BLOOD_EXE` and `FRESH_DB` supplied by
the separately reviewed launcher, the four proposed exact fixed argv
vectors, in order, are:

    BLOOD_EXE --db FRESH_DB check deadline-model --all-errors --no-color
    BLOOD_EXE --db FRESH_DB lint deadline-model --no-color
    BLOOD_EXE --db FRESH_DB --format json test deadline-model --engine vm --timeout 60
    BLOOD_EXE --db FRESH_DB --format json test deadline-model --engine native --release --timeout 60

Those are declarative argv vectors, not shell commands. The launcher must
set the guard's exact allowlisted environment, including `BLOOD_OFFLINE=1`,
`BLOOD_TOOLCHAIN_AUTO=0`, `BLOOD_NO_VERDICT_CACHE=1`. The two existing test
vectors now use global `--format json` before `test` because the pinned
Blood v0.0.22 compact summary does not include names of ordinary passing
tests. The guard pins the source-only parser/receipt-format review at Blood
commit `0d07ddcf89721ce27cff19f8a346029fc0f28937`, Git blobs
`6f78fe4bb8026c94ed527ea973a6413615062175` and
`79b128641d0583f8adad0a33cafbe3557b072aed`. No extra list/help/version
invocation. `--timeout 60` is a bounded test-runner parameter, not a change
to the model's elapsed-time literals.

No native release application, daemon, original Rust build, other test
target, sockets, real clock observation or long 1,170-second run; only
the pure model's native test runner. Max once each approved operation in
order. Abort on first denial/error, unexpected test selection/status,
file/toolchain drift, resource breach or incomplete owned process cleanup.
Retain exact diagnostic hashes and any completed prefix as partial evidence;
do not silently adjust flags/source or retry a denied command. Rehash the
frozen stage, copied inputs and exact allowed toolchain closure after
every operation, including failure paths.

## Required future acceptance evidence (unrun)

Require check exit 0, lint exit 0 with no warnings/errors; VM and native
each exactly 5 picked/5 executed/5 passed, 0 failed/skipped/ignored/refused,
the exact five frozen **named choices** in the structured receipts, no
duplicate/omitted/cached choice, correct observed engine and completed status
per choice. Only an independently verified exact namespace mapping may
bind compiler-qualified names to the five source names. All 41 assertions
remain a frozen source count, not per-assert execution telemetry. Require
actual per-command exit/counts/receipt bytes and digest, verified inputs and
allowed argv/environment digests, resource/cleanup status and no unrun
required operation. If JSON does not establish exact named choices and
noncached execution, the scope is unverified; totals alone cannot qualify.
Compiled output, DB/raw logs, local paths and any actual identifiers stay
private. No success receipt on failure/drift/cleanup errors; no uploads or
external communication by the launcher.

Even a successful future test establishes only deterministic pure numeric
decision behavior on explicit elapsed integer inputs. It does not establish
actual owner scheduler/post-poll/socket lifecycle, physical hard-wall
shutdown, actual 1170s elapsed cutoff, H2 setup failure, real Kaspa
synchronization, current authority, production readiness or a score change.
The earlier real 90s individual timeout and prior provider evidence are
separate, frozen, and not rerun or counted here. No change to frozen
#138/#143/#150 source, PRs or evidence.
