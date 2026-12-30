# BK-IVY-RECONCILE-007 — producer object/link/ELF evidence and path-normalization contract

**SOURCE-ONLY DESIGN / UNEXECUTED.** Assigned by architect review
[#160 comment 8142143156](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/pull/160#issuecomment-8142143156).
Observed main `3358277f696dec50a308e7e6c060026bdf94f1c0`,
`ARCHITECT.json` blob `2d9903a4d8afd50fca80d3899a8f274005eeef11`,
`ARCHITECT-ROADMAP.json` blob `885dae5097eb511e06cee12a5a08869a6ea0727a`.
Roadmap IVY-02 concerns a future distinct producer-only provenance
experiment, not the IVY-03/04 replay gate. Preserve frozen #138
`40323ee047b85cd1c022eed0c49a545a8bbdb00d`, #143
`15b0559d9adaf61dab7cd998f84fc6442b7655fa`, #150
`e3a81fdc9756d629ba0a93268de85302fe7bdc2d`, and #160
`d7bcb81856881c7f83bb68c3320802d13d849504` exactly. No compiler,
codegen, binary launch, socket, runtime, new download, or retry has
been performed by this design. No executable or implementation is
provided. The overall approved scope would need a separately pinned
launcher and observer, reviewed isolation/capacity, and explicit
authorization before any process invocation.

## 1. Immutable historical observations, not new results

The following are from retained contributor receipts and the architect's
reports, not inferred from the present host. Exact public references:

- [#138 review 8140603305](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/pull/138#issuecomment-8140603305): exact-source independent check/lint and 8+8 component tests passed, producer release returned 0, then strict binary equality failed; no later release or socket.
- [#138 contributor report 8140733128](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/pull/138#issuecomment-8140733128): retained contributor IR/object/ELF/provenance observations and unavailable historical command/env fields.
- [#138 review 8140772513](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/pull/138#issuecomment-8140772513): architect counterpart ELF, IR and cache not retained; actual whole-file SHA/size, build log/return and resource receipt survived. Current static tool fingerprints matched as reported, not proof of historical loaded closure. No causal attribution or relaxed equality authorized.
- [#138 original corrected build receipt at frozen head](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/40323ee047b85cd1c022eed0c49a545a8bbdb00d/blood-port/archive-received-version-negotiation/copy-derive-review/NATIVE-COPY-BUILD-VERIFICATION.json), Git blob `cc1c5b1c1ec532c5e79e6fe7a8d474bf46fcd977`.
- [#143 later child build receipt](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/15b0559d9adaf61dab7cd998f84fc6442b7655fa/blood-port/archive-reader-failure-isolation/qa-deadline-review/NATIVE-BUILD-DIGEST-ONLY.json), Git blob `1a8061c24b1a5fb3faa59eb42ef21fc73ec0c154`. Distinct stage, not the #138 expected artifact.

| Artifact / fact | Retained actual value |
|---|---|
| Contributor original and Copy-corrected parent producer (two byte-identical local ELF observations) | 1,837,296 bytes; `1e593ac0ec97e31b2b2fdcc5ab8aa6616384da39733dd99d2e5f070f99a6dd47` |
| Architect actual independent strict-gate producer | 1,812,272 bytes; `b7e0330b8cf5e336755b39245e68194e1e3a1408c53ac854d89da6e4128b8a51`; 25,024 bytes smaller; not retained |
| Later contributor #143 producer, a separate child | 1,837,296 bytes; `6ae92df8703201dc19116da46f7916075a791fd6182a8d049d7b9e9a5214924f`, not the parent expected digest |
| Parent exact staged peer source map | 385 paths; ledger SHA `972630225f1b5b60f1b5dddf6b20524a446a3b5ad97b18025af8d4d832436b56`; producer entry SHA `6b7ea4207f50e6c55f53e52f150e344b22a499a12c1e5765207be67db919bf4e` |
| Actual contributor producer build log digest | `312e6d0c744fa6e940a792c63ddb71e75364922eb15aaa65a49f6b5434d78d3b`; no complete lower-level child argv captured |
| Official Blood distribution, historical nominal backend | Blood 0.0.22 bundle SHA `f2189452575967f00d754e8a9c67dc6a915f9d8e8110b65514dcf52547e20b7b`; Debian Clang/LLD 19.1.7 recorded; library/CRT and actual selected historical child closure remain unobserved |
| Retained contributor actual generated entry IR, both parent builds equal | literal source_filename-inclusive text span 658,857 bytes SHA `27f6a082c29e869f61e87916a2047659e7dac6deda95368ef99e8610a49c2736`; data-layout-start span 658,831 bytes SHA `cb7c3c45e191ebbf69d5ce2752afc74b2ebf4dcc115b00cc116f1442acf309e5` |
| Literal entry IR target | `x86_64-unknown-linux-gnu`, `target-cpu=x86-64-v3`; zero explicit `target-features` literal; 133 retained compiler guard profiles agree on target CPU. This does not establish every generated object's target or actual historical linker flags |
| Retained mixed two-target native object-cache ledgers | original 233 (`a0ff3ffa7af6ae14d7c67bbb0d61b3c6ae5b76a7a18008c79fa561533d40e386`), corrected 233 (`299f853555479c569185e95a0aea1cecf45395ea5ecf88542c18b32a2cffd017`); 229 shared names/content equal (`f920e3f7a07313734897853b063a99031751f88a0df9bf832a3b32fd73a8c36d`); combined producer/server cache, **not** actual producer link-member roster or order |

Retained literal IR extraction rule for the historical comparison: from
first `source_filename = "blood"` LF through contiguous tab/LF/CR/printable
ASCII until the first non-text byte after target data layout. Preserve a
future complete original IR artifact digest alongside any derived span;
do not treat a derived span as the full serialized/backend input. The
separate compiler/codegen observer lane owns that capture. The actual
historical full environment, selected backend/compiler child argv,
linker argv, ordered object/response/archive/member closure, and architect
counterpart artifacts are unavailable. A current tool fingerprint or
default is not a historical observation. No new cause is established.

### Known exact parent ELF baseline

Retained parent ELF metadata receipt `CONTRIBUTOR-PRODUCER-ELF.json`
SHA `b7c118b4315064f0b336eb6f735512ee21d6bd3a2066aa4d3c89f6024ff9af3d`;
retained codegen receipt `RETAINED-PRODUCER-CODEGEN-PROVENANCE.json`
SHA `645236d930022fc9dba7989ba0f778bb0b2ee7f8c1a19654c1a0b5f2be897208`;
retained/current ABI observations receipt `PRODUCER-ABI-OBSERVATIONS.json`
SHA `e09b75cfc01dbc19831ddf9ce6b28675a0c9e150f05f08c0ea49dc1fe144de80`.
No raw host path or private blame text is required for this plan.

Parent ELF64 little-endian, x86-64 System V, DYN PIE, entry `0x38a00`,
12 program headers, 33 section records; Linux ABI note 3.2.0;
interpreter `/lib64/ld-linux-x86-64.so.2`, `DT_NEEDED=[libc.so.6]`, no
RPATH/RUNPATH, BIND_NOW/PIE and packed RELR, no observed GNU build-ID or
GNU ISA-property declaration. Recorded version needs GLIBC through
2.34 plus GLIBC_ABI_DT_RELR, not a proof of minimum compatible distro.
The ELF comment includes GCC Debian 14.2.0-19 and Debian LLD 19.1.7.
An absent build ID/cpu property is an observation, not another unknown
historical target flag reconstructed from the binary.

Selected file-backed sections (the complete 33-row metadata receipt is
retained by digest above):

| Name | Bytes | Raw section SHA256 |
|---|---:|---|
| `.text` | 1,563,788 | `c06df01f0bdfd120dfbd199fb10a60e8d913765c48bd4eb03f176aedb210a02e` |
| `.blood_blame` | 62,611 | `530e2b2684e55f8406243d508d92813a43fc73dd69a9ecc097ea712dac7470a2` |
| `.data.rel.ro` | 39,068 | `9673be16ca3ec50c9503587eb8432e43c6862d80cbe676d7fd993e940ef6d796` |
| `.rodata` | 158,924 | `f5f63248262004f7937c56e65c182377348526fe3644208f3f056a6c8b902e9e` |
| `.comment` | 58 | `41b460d03a0f65bc60519143c1f46370a6286f05ae79ca85b1c1c038fb0089f9` |

`.bss` is SHT_NOBITS, 112 logical bytes, no file-byte hash; do not
invent a file-byte hash of memory that is not present in the ELF.
Original-versus-later **contributor** comparison found 27 of 30 common
file-backed sections identical; 5,506 differing file bytes total in
`.blood_blame` (5,030), `.text` (93), `.data.rel.ro` (383). The prior
review observed address/reference shifts for some entries; those do not
establish semantic equivalence of all changed data or a cause for the
architect's different-size artifact. Different section hashes, relative
addresses and metadata are genuine raw differences. Do not erase them.

## 2. Proposed future diagnostic observation scope (not a runner)

Only one newly approved exact **producer release build** on a fresh
source-qualified stage may be proposed by the integrated plan. Its
source/target/flags, exact permitted compiler and environment, approved
observer implementation, child process ownership, isolation, capacity
and overall limits are owned by the corresponding separate review lanes.
This lane specifies what observation is necessary, not a way around
missing observation permission or an alternative execution route.

An observer must only observe the exact process tree in the approved
disposable root and allowlisted read-only build closure; never inspect
unrelated processes, host credentials or inherited private files. Any
observer/tool must be pinned and separately permitted. No privileged,
alternate executor, host-monitoring workaround, injected preload,
rewritten compiler/driver, changed backend flags/profile, altered cache
keys or extra compile/link passes to force a desired artifact. If the
observer cannot capture actual selected inputs before teardown using
the approved method, mark them unobserved and stop; do not reconstruct
as an observed fact. Instrumentation itself may affect environment or
scheduling; record its exact method/configuration as experiment
provenance, never assume no effect on final bytes. Actual old build
recipe is historical context only, not executable authority.

### A. Per-object byte provenance

Proposed local-only evidence ledger `OBJECT-ARTIFACTS.json`:

- `process_event_ref` and `generation_ordinal` refer to that approved
  attempt's owned compiler/codegen invocation and order; actual selected
  producer object, temporary object, generated object, CRT object,
  static archive, shared library or linker-script roles remain distinct.
  Record observed path identity and exact bytes/SHA256 while the
  artifact is still available, before scratch disposal. Stable row ID
  links to compiler/codegen unit receipt when actually observed. One
  mixed cache listing must never be asserted as producer membership.
- For each closed/stable actual generated input, record exact observed
  file kind, size, raw SHA256 and, for ELF objects, e_type/class/machine/
  section summary and observed target association if available. An
  input observed only as a planned argv value is not proof its bytes
  were selected. If transient files were not captured before removal,
  record `null` with missing reason; never fill from an old object.
- Verify immutable source/toolchain/CRT inputs before and after, record
  resolved symlink target under allowed roots, fail on unexpected input
  drift, object mutation between observation and use, path escape or
  invalid file extent. Do not follow unrelated paths to complete a map.
  Record duplicate uses separately in link occurrence ledger; repeated
  equal content does not collapse input order.

### B. Actual driver and linker invocation/input closure

Proposed local-only `LINK-INVOCATION.json` and ordered
`LINK-INPUT-OCCURRENCES.json` record:

1. Actual producer driver and actual descendant linker invocation,
   separately identified by approved event/parent references. For each,
   actual executable bytes/hash, argv as a vector with token boundary
   and position (not a reconstructed shell string), cwd, relevant
   allowlisted environment reference, target/profile controls, exit
   status, and known output path identity. If only the compiler driver
   command was observed, mark actual linker argv absent. Never infer
   actual invocation from a default tool path, a compiler comment or
   an intended plan.
2. Raw ordered tokens including repeated inputs and flags: explicit
   objects, CRT startup/termination, `-L` search order, `-l` requests,
   groups/start/end, whole-archive/as-needed, static vs dynamic mode,
   link/optimization/relocation/profile flags, linker scripts, output
   identity, runtime/ABI libraries. Record actual resolution or explicit
   unknown. `DT_NEEDED` after link is not an inventory of all linked
   inputs and cannot establish static archive or CRT order.
3. If an actually consumed response file or linker script is observed,
   hash its original bytes before deletion and record its reference at
   the original argument ordinal; preserve nested expansion order only
   with exact known tool grammar. Keep both raw argument receipt and
   separately expanded view. For `-l` or archive groups, distinguish
   command-ordered archive occurrence from actual member selection/order
   when (and only when) independently observed. Do not infer member
   inclusion by reading archive TOC or seeing a symbol in the output.
   Record actual file hash/size and role for each observed resolved
   library, CRT and script input. Candidate file fingerprints or names
   in current ELF metadata remain candidate-only evidence.
4. Bind each observed occurrence to its exact object ledger row or
   immutable tool/ABI closure entry. Preserve duplicate file use and
   ordinal, archive members if actually recorded, order/group nesting
   and exact path role. Record unresolved actual inputs and reasons;
   if any required observation is missing, malformed or outside the
   approved closure, withhold complete link provenance claim. No extra
   link pass, map-file flag or relink to fill an unavailable record.

### C. Untouched final producer ELF

Proposed local-only `ELF-RAW-METADATA.json` of the completed producer,
read-only **before** disposable teardown; not an application test:

- Bind build attempt, approved source closure, actual linker output
  identity, successful producer release exit, stable regular file size
  and exact full-file SHA256 before any inspection. Preserve original
  bytes; read the same file, not stripped/repacked/patched/debug-adjusted
  output. Never run the producer, even to get version/help; never load
  it to discover links. Use only separately approved pinned bounded
  metadata parser, not a target-executing dependency probe.
- ELF header: 32/64 class, endianness, ABI/type/machine/flags, entry,
  program/section table offsets, counts and entry sizes; retain exact
  observed program header rows type/flags/offset/vaddr/paddr/filesz/
  memsz/align; verify all file-backed extents with bounded arithmetic.
- Section ledger indexed by **actual table ordinal** (names may repeat),
  include name/type/flags/address/file offset/size/link/info/alignment/
  entry size and SHA of the exact within-bounds file bytes. SHT_NOBITS
  records logical size and `raw_section_sha256=null`; retain null/empty
  cases distinctly. Parse bounded header/string table safely; reject
  malformed/truncated spans rather than guessing. Whole-file hash is
  not derived by concatenating/sorting section hashes; padding, headers
  and layout still matter. Do not omit `.blood_blame`, `.comment`, data
  relro, relocations or notes because they appear unstable.
- Dynamic and ABI observations: interpreter, ordered DT_NEEDED,
  RPATH/RUNPATH, dynamic flags, relocation summaries (RELR and others),
  GNU ABI/build ID/property note presence/data/digest, symbol-version
  requirements and link/compiler comment if safe. A missing note is an
  observed absence only when table parse is complete. Report actual ELF
  facts and digest of potentially path-bearing metadata, not raw blame,
  string/symbol table or host paths. Backend target CPU/features must
  come from actual generated target evidence, not ELF machine name.
- Rehash untouched ELF after metadata collection; compare stable size
  and raw digest and retain actual artifacts/receipts through qualified
  teardown. Any failed parse, unexpected file change or unavailable
  observer/data is diagnostic incomplete, never corrected by modifying
  or executing the file. No old ELF is substituted.

## 3. Raw versus sanitized path normalization (reporting only)

Normalization is a separately labeled **projection of records**, never
an input policy, compiler option, emitted IR/object/ELF rewrite, strip,
build-ID regeneration, symbol edit, address relocation, byte masking,
or equality condition. Every file identity compares original raw
bytes/size/SHA, including any embedded path string. The same strict
historical #138 mismatch remains even if normalized record fields or
future entries happen to align. Do not use a normalized `.blood_blame`
string, object or metadata digest as a substitute for actual artifact
digest. Raw local logs and paths/argv bytes are retained only within
approved bounded private evidence, never exported.

Proposed sanitized `NORMALIZED-PROVENANCE.json` with `schema_version`,
`raw_manifest_sha256`, actual `capture_complete`, stable row IDs and
role-relative path aliases. Predeclare an allowlisted mapping of exact
approved roots to distinct labels (`SRC`, `RUN`, `TOOLCHAIN`, `SYSROOT`,
`ABI`, and any approved additional closure root). Map only complete path
components, no arbitrary substring replacement; for nested roots use a
documented unambiguous longest exact component rule. Preserve the
original relative components, occurrence and lexical/path-role versus
resolved-object relationship separately. Do not collapse two paths merely
because byte digests match. Detect label collision and unapproved/escaping
path, unknown grammar or redaction ambiguity; never create a synthetic
known input when unknown. Any unknown private path/value is represented
as `unobserved`/`redacted` with safe role/ordinal/reason, raw receipt
remains private. No identifying paths, raw user values, process IDs or
host IDs in public projection or digest of individual private strings.

For argv use exact parsed token boundaries/positions in raw receipt and
separate normalized record. Map path-bearing option values only through
the explicitly reviewed grammar; for compound tokens/response syntax
with unknown grammar, retain safe token kind/order and mark value
unavailable, not a global search-replace on arbitrary text. Do not erase
nonpath flags, duplicate inputs, group ordering, actual choice or empty
argument boundaries. A resolved path and an invocation spelling are
distinct metadata, not normalization targets to merge. Ordered arrays
stay ordered; only dictionary keys may be sorted for deterministic
schema serialization. Use review-approved canonical UTF-8 JSON with
defined separators/newline and no floats for sizes, order or hashes;
specify exact canonicalization in the integrated manifest if later
implemented. Hash that projection separately and bind raw receipt
length/hash, observation state and schema version. A projected equality
can localize a difference in observed metadata, never certify raw byte
identity or prove unobserved historical behavior.

## 4. Evidence bounds, comparison, and unconditional stop

These are proposed bounded artifacts, not existing captured results:

| Logical evidence | Retained raw privately | Sanitized report |
|---|---|---|
| `OBJECT-ARTIFACTS.json` | actual object/cache row and raw file identities only within approved closure | observed selected/generated/cache counts, ledger hash, missing records; no mixed-cache roster equivalence |
| `LINK-INVOCATION.json` / `LINK-INPUT-OCCURRENCES.json` | actual owned process argv/input/order, bounded response/closure records | safe ordered roles/counts, exact tool/input digests, actual-vs-expected flags and missing reason |
| `ELF-RAW-METADATA.json` | untouched whole-file and bounded per-segment/section/dynamic data | raw size/SHA, indexed section digests and structural facts, original-vs-new exact comparison |
| `NORMALIZED-PROVENANCE.json` | exact local raw-to-normalized mapping and receipt digests | role-relative projection with separately labeled comparison/hash and unavailable fields |

Before any future attempt, the integrated approved launcher must pin
explicit count, byte, time, CPU, memory, disk and owned-process limits,
including this observer's capture/parse budget. Proposed metadata
ceiling for review: ≤1,024 distinct object rows, ≤2,048 ordered link
input occurrences (including archive member rows if observed), ≤256 ELF
section rows, ≤128 program header rows, and bounded token/response/trace
bytes within the integrated run-data cap. These are diagnostic evidence
policy ceilings, not expectations of actual counts and not Kaspa rules;
the complete overall approved cap and stricter sublimits always prevail.
For missing actual link or path resolution due to cap, record exact
incompleteness and stop rather than widen limits, redo the command,
generate an extra file, or investigate another unrelated system. No
broad trace or unconstrained cache copy; capture file digests before
teardown without duplicating full raw objects or exporting binaries.
No success record if qualified owned process cleanup, final source/tool
rehash, stable final output or required evidence capture is incomplete.

Compare new actual result to retained contributor baseline (whole ELF
first as strict raw SHA and size, then actual IR span where comparable,
actual object/member sets/order where observed, ELF section/segment
layout and bytes). Distinguish `observed_equal`, `observed_different`,
`not_observed`, and `not_comparable` for every field. Only one common
captured dimension can be compared at a time. Existing old mixed cache
does not supply historical actual link order; the architect counterpart
retained only whole digest/size/log/return/resource receipt. New actual
hash equality with the old contributor is at most a new diagnostic
observation, not resolution/waiver of the architect's prior mismatch;
new difference is retained, no retry. No unique historical cause can be
asserted when the distinguishing historical observations are absent.

**Always STOP after the producer-only diagnostic observation and
independent cleanup, whether digest equals the old contributor, equals
the old architect report, differs from both, or capture is incomplete.
No next release role, no producer/application launch, no fixture/archive
replay, no socket, no public/current authority, no deployment, no funds,
no score.** A future separate architect decision and exact authorization
would be required even to consider BK008 parent→child independent
replay. No old binary substitution, original strict-identity relaxation,
or automatic continuation on hash equality. This document and the
integrated proposal are design-only and do not authorize such work.
