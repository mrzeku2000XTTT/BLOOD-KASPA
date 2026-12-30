# Proposed verification matrix — actual compiler/runtime UNRUN

This document is a portable project-local CLI **plan**, not a launcher, grant of permission, or a way around an earlier environment refusal. Use already accessible files and already installed approved tools. No Cargo/registry/tool download, no mounting, namespace setup, socket/listener, network route, daemon or wallet. The original source and this draft remain read-only. Actual runtime requires independent review, fresh separate explicit authorization for a genuine qualified offline serial lane, no competing compiler, a fresh isolated writable scratch area with the approved **256 MiB hard limit and 224 MiB monitor**, and monitored resource floors (parent scratch >2.6 GiB, host available memory >4.2 GiB, source filesystem free >=1.15 GiB). Exact new footprint is unproven. This document does not establish/provide that environment or monitor; if it's not available, report BLOCKED and stop. Keep all existing no-retry/first-refusal boundaries. Do not execute the following compiler matrix on an otherwise unqualified host.

## A. Existing file roots and source checks only

Set these local paths to **existing authorized checkouts**: `CHECKOUT` is the BLOOD-KASPA root containing `blood-port`; `RUST_REF` is the pinned upstream source checkout (exact revision in SOURCE-PINS); `PKG` is the draft folder, and `EXPECTED_PACKAGE_MANIFEST` is the exact manifest SHA256 from the independently reviewed draft. Use absolute paths. Python 3.9+ with assertions enabled and UTF-8. `PKG` may be inside the project; do not create an output stage there. Do not infer approval from self-hashing an unreviewed package.

Read-only checks (safe to run without a compiler, no output stage created):

```sh
python3 -B -X utf8 "$PKG/prepare_stage.py" \
  --repo-root "$CHECKOUT" --rust-reference-root "$RUST_REF" \
  --manifest-sha256 "$EXPECTED_PACKAGE_MANIFEST"
python3 -B -X utf8 "$PKG/derive_static.py" \
  --repo-root "$CHECKOUT" --rust-reference-root "$RUST_REF"
```

Expected source-only facts: eleven main and six original exact Git/SHA/length identities; four retained sources + two additive sources = six files/162,969 bytes, no capabilities, stage ledger `738332017816ca93095c2e3966fd055fe3ff6ca3c482b23b892fae82d9f0fdc1`; expected projection rows 112, prior/new named tests 109/6. Static projector independently extracts the original methods, reconstructs expected vectors and exact source/fixture bytes, and refuses mismatch. It never edits the package. A static pass says nothing about actual compilation or process behavior. The original canonical owner remains unchanged and unsupported aliases do not gain peer authority.

## B. Future authorized actual testing only

Only after the separate qualified serial lane above is genuinely available and approved, establish `SCRATCH` as the **already-qualified** absolute empty writable scratch root separate from both source checkouts. Keep all copies/logs/compiler DB/cache/home/temp under that cap. The root/supervisor must enforce monotonic deadlines, memory, stage and source/tool/fixture identities, process cleanup and isolation before/during/after each actual child; no hard wall-time claim from these command snippets. Before every child recheck inputs; after output interpretation recheck all stage/inputs/tool pins, exact private copied Rust source and observed newly built binary SHA256/size if present, log identities, per-lane and total sampled time, cap and isolation **before** crediting any result. Stop on any nonzero unexpected exit, unsupported output, advice, resource-refusal, missing source, linker mismatch, or cap/time threshold. Retain error receipts, run no further commands and never silently retry or substitute an executable. No prior executable accepted as a fresh projection build.

Explicit source materialization only, with exact fresh new destination under that existing qualified scratch (this utility itself executes no compiler):

```sh
python3 -B -X utf8 "$PKG/prepare_stage.py" \
  --repo-root "$CHECKOUT" --rust-reference-root "$RUST_REF" \
  --manifest-sha256 "$EXPECTED_PACKAGE_MANIFEST" --materialize "$SCRATCH/stage"
```

Use only existing, explicitly selected local `RUSTC`, `RUST_SYSROOT`, `BLOOD` and `BLOOD_CC` paths and already available native linker/runtime libraries. Pin exact tool versions/hashes, actual local sysroot and selected linker identities before any run. Prior relevant compiler versions are Rust 1.85.1 and Blood 0.0.22; this draft does not certify the availability or compatibility of any locally installed version. If the prerequisite tool is absent, stop, not install or auto-fetch. Record actual version outputs and full command/exit statuses. The proposed std projection needs no Cargo or crate dependencies. Use an offline private environment with HOME, TMPDIR, XDG_CACHE_HOME, XDG_CONFIG_HOME, XDG_DATA_HOME, XDG_RUNTIME_DIR and BLOOD_PKG_CACHE under the approved scratch, and exact `BLOOD_OFFLINE=1`, `BLOOD_TOOLCHAIN_AUTO=0`, `BLOOD_NO_VERDICT_CACHE=1`, selected existing `BLOOD_CC`. Do not inherit uncontrolled compiler/linker flags. Commands below show only the intended test matrix; run each independently under the approved supervisor, not a blind shell sequence. Use new scratch-local `logs`, separate verified projection copy `reference.rs` and fresh (absent) `network_id_reference` binary. Prior to building, compare the private copy against the pinned projection digest/size and retain that pin. Reject any preexisting output target. Direct original expected bytes are in PKG, not created from candidate outputs.

| Phase | Command shape and exact future evidence |
|---|---|
| Rust version | `"$RUSTC" --version` (record actual pinned executable identity and output) |
| Rust fresh compile | `"$RUSTC" --sysroot "$RUST_SYSROOT" --crate-name network_id_reference --edition=2021 -C opt-level=1 -C debuginfo=0 -C codegen-units=1 -C strip=symbols -C overflow-checks=on "$SCRATCH/reference.rs" -o "$SCRATCH/network_id_reference"` (first exact exit0, stdout/stderr empty; pin observed fresh output SHA256 and exact positive size **before** credit; no download/fallback) |
| Two Rust projections | Each independently invoke `"$SCRATCH/network_id_reference"`; require exact exit0/empty stderr, both outputs byte-identical to `EXPECTED-RUST-OUTPUT.tsv` (112 expected rows, independent reference), and same exact binary/copy before/after both. A file mismatch means stop. |
| Blood version | `"$BLOOD" --version` (record actual tool identity/version) |
| Blood check | From only exact six-file `"$SCRATCH/stage"`, `"$BLOOD" --db "$SCRATCH/blood-db" check`; exact exit0, `ok: check`, empty stderr. |
| Blood lint | Same private stage and compiler DB: `"$BLOOD" --db "$SCRATCH/blood-db" lint`; exact exit0, `ok: 0 lint findings`, no extra advice/diagnostic, empty stderr. |
| Blood VM | `"$BLOOD" --db "$SCRATCH/blood-db" test --engine vm --timeout 180`; all115 picked/executed/passed, zero failed/skipped/refused, no unexpected output. |
| Blood native release | `"$BLOOD" --db "$SCRATCH/blood-db" test --engine native --release --show-output --timeout 180`; exact115 named owner groups (109 prior+6 new), each once and `pass cases=1`, exact summary, zero failed/skipped/refused, empty stderr. No dependency-wide test or row inflation. |

Record logs separately with fixed names `rust-build.out`/`.err`, `rust-a.out`/`.err`, `rust-b.out`/`.err`, `blood-check.out`/`.err`, `blood-lint.out`/`.err`, `blood-vm.out`/`.err`, `blood-native.out`/`.err` in qualified scratch `logs`. Also record actual compiler versions, commands, exit values, before/after source/tool hashes and sizes, full resource guard/cleanup record in a separate source-bound run receipt. Do not fabricate or overwrite actual output. Keep full log files private to the test until scope-approved publication; expected static source fixtures are public. Expected compiler summary `ok listed=0 picked=115 executed=115 passed=115 failed=0 skipped=0 refused=0`. Native exact grammar is pinned as proposed in `verify_outputs.py`; different actual output format is a HOLD for separate review, not excuse to relax into count-only acceptance. Diagnostic log cap 1 MiB per child; whole lane <=600s observed; per-child planned monitored deadline caps Rust version20s/build180s/each projection30s, Blood version20s/check120s/lint120s/VM240s/native360s (test case timeout180s), no fallback.

## C. Exact final source and supplied-log comparisons

After each child and final (supervisor still independently verifies actual isolation/tool/copy/binary/resource/elapsed before credit), read-only source and stage verification:

```sh
python3 -B -X utf8 "$PKG/prepare_stage.py" \
  --repo-root "$CHECKOUT" --rust-reference-root "$RUST_REF" \
  --manifest-sha256 "$EXPECTED_PACKAGE_MANIFEST" --verify-stage "$SCRATCH/stage"
```

The final optional helper only compares caller-supplied log content and exact private binary/copy pins. Obtain `BUILD_SHA256` and `BUILD_BYTES` from the same actual newly built, independently observed output at its build acceptance gate, not from a previous executable, not inferred from a supplied log, and recheck them after each child. It accepts no runtime steps, and matching files cannot prove they were really executed:

```sh
python3 -B -X utf8 "$PKG/verify_outputs.py" \
  --evidence-dir "$SCRATCH/logs" --reference-copy "$SCRATCH/reference.rs" \
  --binary "$SCRATCH/network_id_reference" \
  --expected-binary-sha256 "$BUILD_SHA256" --expected-binary-bytes "$BUILD_BYTES"
```

Future receipt must state exactly what executed, source/tool pins, exit statuses, raw expected-vs-observed comparison and any partial results. A static source pass or supplied-output check alone does not prove the two actual Rust processes, new six Blood groups, previous109 regressions, native or VM parity, live config, raw peer normalization or current block admission. No transactions, SDK Borsh claim, live network or authority follows. Do not merge the proposed overlay into the canonical owner or consumer before actual source-bound runtime and independent review.
