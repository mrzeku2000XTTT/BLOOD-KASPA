"""BK005 source-only H2 setup case matrix, for independent review only.

No CLI, import-time I/O, socket construction, or test execution is performed
by this draft. Its sole future runner entry is deliberately disabled until a
new independently reviewed and authorized version enables execution. The
future runner must use the exact original isolated archive harness, fresh
source-qualified build receipts, and a distinct test-only provider stage.
"""
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

# A future, approved, separately reviewed successor may enable the entry.
# This draft cannot execute the fixture through its supported entry point.
_EXECUTION_ALLOWED = False
MAIN_REF = "d6e6547431d3c49d009d0f05ce8fae71d0d38229"
DEPENDENCY_HEAD = "15b0559d9adaf61dab7cd998f84fc6442b7655fa"
ORIGINAL_HARNESS_SHA = "4cb121ef160b0d049230d1623ae4f6a0d7823ea996abfdc542d09e24fd243489"
ORIGINAL_DYNAMIC_SHA = "e17a3fb405a743ce92cff69a2a8dabbb0c211bb8075d7dbe13d4ab9c4bf718a8"
ORIGINAL_FIXTURE_SHA = "21fa33b9491441eed01d374dc5b3c28c1d92f02b6f8f5188cc67a7c7e044a72c"
SETUP_STDERR = [
    "BK005 TEST-ONLY TYPED H2 SETUP INJECTED acceptIndex=1 actualOsFailure=false actualPrepareSocketCalled=false ownedFdConsumed=true",
    "archive peer reader h2 setup refused",
]


def _sha_file(path):
    with Path(path).open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


def _json_digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def _valid_sha(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _validate_source_and_build_context(ctx, contract):
    """Future precondition; no source or runtime authority derived from a path name.

    The outer approved runner must supply its independently verified immutable
    build receipt, not a retained binary as a substitute for a failed earlier
    reproduction. Local runtime hashes are compared to those actual newly
    recorded source-qualified outputs. This draft makes no current build claim.
    """
    assert contract["review_base_main"] == MAIN_REF
    assert contract["dependency_head"] == DEPENDENCY_HEAD
    assert contract["status"] == "SOURCE_ONLY_UNEXECUTED"
    source_root = Path(ctx["fixture_source"]).resolve(strict=True)
    orig = source_root / "blood-port/archive-live-on-demand-peer/verify_live.py"
    dynamic = source_root / "blood-port/archive-live-dynamic-receiver"
    fixture = dynamic / "FIXTURES.json"
    assert _sha_file(orig) == ORIGINAL_HARNESS_SHA
    assert _sha_file(dynamic / "verify_live.py") == ORIGINAL_DYNAMIC_SHA
    assert _sha_file(fixture) == ORIGINAL_FIXTURE_SHA
    assert json.loads(fixture.read_text()) == ctx["j"]
    input_receipt = source_root / "blood-port/archive-ordinary-native-peer/PEER-SOURCE-RECEIPT.json"
    assert _sha_file(input_receipt) == contract["original_fixture_source_receipt_sha256"]
    fixture_inputs = json.loads(input_receipt.read_text())["fixtureInputs"]
    assert len(fixture_inputs) == contract["future_reference_protobuf_verifier"]["reference_inputs"] == 11
    for rel, pin in fixture_inputs.items():
        base = ctx["o"].inputs if rel.startswith("input-vtk/") else ctx["o"].plans
        path = base / Path(rel).name
        assert path.stat().st_size == pin["bytes"] and _sha_file(path) == pin["sha256"]
    # The original observed_event closure independently verifies every event
    # with this exact reviewed decoder; no substitution on missing identity.
    assert _sha_file(Path(ctx["pro"])) == contract["future_reference_protobuf_verifier"]["sha256"]

    # Future separate-reviewed build evidence must include exact source ledger
    # for each executable, fresh-build/postbuild closure and actual binary digest.
    # No old expected ELF hash is treated as a replacement for an actual result.
    actual = ctx["reviewed_fresh_build_receipt"]
    assert actual["review_base_main"] == MAIN_REF
    assert actual["dependency_head"] == DEPENDENCY_HEAD
    assert actual["fixture_only_provider"] is True
    assert actual["newly_verified_source_bound_builds"] is True
    assert actual["no_retained_binary_substitution"] is True
    assert _valid_sha(actual["actual_toolchain_provenance_sha256"])
    assert _valid_sha(actual["actual_compiler_link_trace_sha256"])
    rows = actual["roles"]
    assert set(rows) == set(contract["future_build_roles"])
    for role, want in contract["future_build_roles"].items():
        row = rows[role]
        assert row["source_ledger_sha256"] == want["source_ledger_sha256"]
        assert row["entry"] == want["entry"]
        assert row["fresh_build"] is True and row["returncode"] == 0
        assert row["postbuild_source_unchanged"] is True
        assert _valid_sha(row["sha256"]) and row["bytes"] > 0
        binary = Path(ctx["executables"][role]).resolve(strict=True)
        assert binary.is_file() and binary.stat().st_size == row["bytes"]
        assert _sha_file(binary) == row["sha256"]
    # The original caller already owns and verified the original producer and
    # fixture-only provider subprocesses. Verify their actual paths match the
    # separately reviewed receipt (the argv/log launcher is owned by that caller).
    assert Path(ctx["o"].producer).resolve() == Path(ctx["executables"]["producer"]).resolve()
    assert Path(ctx["o"].server).resolve() == Path(ctx["executables"]["fixture_provider"]).resolve()
    assert len(ctx["events"]) == 459 and ctx["events"] == ctx["prior"]["events"]
    assert len(ctx["ph"]) == 8 and len(ctx["sh"]) == 35
    return rows


def run_cases(ctx):
    """Future original-harness hook; this exact source-only version always refuses."""
    if not _EXECUTION_ALLOWED:
        raise RuntimeError("BK005 source-only draft; no build or socket execution authorized")
    here = Path(__file__).resolve().parent
    pinned_contract = here / "DRIVER-EXPECTED-CONTRACT.json"
    assert _sha_file(pinned_contract) == "623f56fe820cbfecacb8dd6faff8410fb0d88d57edc18b96eb0e7b1bd0e98976"
    contract = json.loads(pinned_contract.read_text())
    helper = here / "h2_local_probes.py"
    assert _sha_file(helper) == contract["helper_source_sha256"]
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("bk005_exact_local_probe", helper)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return _run_owned_cases(ctx, contract, module.injected_setup_probe)


def _run_owned_cases(ctx, contract, setup_probe):
    if not _EXECUTION_ALLOWED:
        raise RuntimeError("BK005 source-only draft is disabled")
    # In the future reviewed version, the caller is the original pinned same-
    # running archive harness after its producer/state preflight. No network
    # access is initiated outside its private PID/network namespace.
    assert os.getpid() == 1
    ctx["check"]()
    build_rows = _validate_source_and_build_context(ctx, contract)
    provider, provider_out, provider_err = ctx["c"], ctx["cl"], ctx["ce"]
    assert provider.poll() is None
    j, o = ctx["j"], ctx["o"]
    iso, check, observed_event = ctx["iso"], ctx["check"], ctx["observed_event"]
    stop, exact_disk = ctx["stop"], ctx["exact_disk"]
    pp, proof, ph, sp, state, sh = (ctx[k] for k in ("pp", "proof", "ph", "sp", "state", "sh"))
    local = o.plans / "local-prefix.bin"
    assert _sha_file(local) == j["source_sha"]
    expected = j["cases"][0]["events"]
    assert len(expected) == 146
    assert sum(x["direction"] == "send" for x in expected) == 26
    assert sum(x["direction"] == "recv" for x in expected) == 120
    assert sum(x["count"] for x in expected if x["field"] == 41) == 112
    assert sum(x["direction"] == "recv" and x["field"] == 2 for x in expected) == 108

    owned = []
    outcomes = {}
    disk_checks = 0

    def archive_unchanged():
        nonlocal disk_checks
        assert exact_disk(pp, proof) == ph and exact_disk(sp, state) == sh
        disk_checks += 1
        check()

    def provider_lines():
        return provider_out.read_text().splitlines()

    def wait_marker(pattern, seconds=30):
        end = time.monotonic() + seconds
        rx = re.compile(pattern)
        while time.monotonic() < end:
            check()
            hits = [(i, m) for i, line in enumerate(provider_lines()) if (m := rx.fullmatch(line))]
            if hits:
                assert len(hits) == 1
                return hits[0]
            if provider.poll() is not None:
                raise RuntimeError("owned provider exited before required marker")
            time.sleep(.025)
        raise TimeoutError("provider receipt absent")

    def launch(index, role, version=None, reader=None):
        assert index not in outcomes
        home = o.run_root / f"bk005-case-{index}"
        assert not home.exists()
        env = iso.isolated_env(home)
        exe = Path(ctx["executables"][role]).resolve(strict=True)
        assert _sha_file(exe) == build_rows[role]["sha256"]
        if role in ("held_requester", "reconnect_requester"):
            assert version in (10, 11) and reader in (17, 18)
            shutil.copyfile(local, home / "local-prefix.bin")
            mode = "full-held" if role == "held_requester" else "full"
            cmd = [str(exe), str(ctx["port"]), str(home / "local-prefix.bin"),
                   mode, str(version), str(reader)]
        else:
            assert role == "negative" and 3 <= index <= 12
            cmd = [str(exe), str(ctx["port"]), "p0"]
        stdout, stderr = home / "stdout", home / "stderr"
        # Reserve ownership before process creation; assign the returned handle
        # immediately into this existing record, inside the file context. No
        # post-launch assertion or subsequent bookkeeping can strand the child.
        case = dict(index=index, role=role, reader=reader, version=version, home=home,
                    proc=None, out=stdout, err=stderr)
        owned.append(case)
        with stdout.open("xb") as x, stderr.open("xb") as y:
            case["proc"] = subprocess.Popen(cmd, cwd=home, env=env, stdin=subprocess.DEVNULL,
                                            stdout=x, stderr=y, start_new_session=True)
        proc = case["proc"]
        assert all(other is case or other["proc"] is None or proc.pid != other["proc"].pid
                   for other in owned)
        assert proc.pid != provider.pid and proc.pid != ctx["s"].pid
        return case

    def wait_child_marker(case, pattern, seconds=30):
        end = time.monotonic() + seconds
        rx = re.compile(pattern)
        while time.monotonic() < end:
            check()
            hits = [line for line in case["out"].read_text().splitlines() if rx.fullmatch(line)]
            if hits:
                assert len(hits) == 1
                return
            if case["proc"].poll() is not None or provider.poll() is not None:
                raise RuntimeError("owned fixture child closed before expected marker")
            time.sleep(.025)
        raise TimeoutError("requester marker absent")

    def accept_and_ready(case):
        n = case["index"]
        ai, _ = wait_marker(rf"ARCHIVE PEER TRANSPORT ACCEPT {n} active=1")
        ri, _ = wait_marker(
            rf"ARCHIVE PEER SESSION READY {n} reader={case['reader']} protocol={case['version']}"
        )
        assert ai < ri
        return ri

    def partial_failure_absent(index):
        lines = provider_lines()
        assert not any(
            row.startswith((
                f"ARCHIVE PEER READER CONNECTION {index} CLOSED ",
                f"ARCHIVE PEER PROTOCOL {index} ",
                f"ARCHIVE PEER SESSION READY {index} ",
                f"READ REQUEST {index} ",
                f"READ RESPONSE {index} ",
            )) for row in lines
        )

    def normal_read(case, held):
        n = case["index"]
        assert case["proc"].wait(timeout=75) == 0
        assert case["err"].read_bytes() == b""
        child = case["out"].read_text().splitlines()
        z = j["expected"]
        loc = (
            f"LOCAL PREFIX count=212 point={z['point']} tip={j['local_tip']} "
            f"root={j['local_root']} sequence={j['local_sequence']} "
            f"source={j['source_sha']} archivalOnly=true currentAdmission=false"
        )
        assert [x for x in child if x.startswith("LOCAL PREFIX ")] == [loc]
        assert [x for x in child if x.startswith("DYNAMIC HANDSHAKE ")] == [
            f"DYNAMIC HANDSHAKE {case['version']} matched_pong=true PID {case['proc'].pid}",
            f"DYNAMIC HANDSHAKE protocol={case['version']} localArchiveOnly=true reader={case['reader']}",
        ]
        assert [x for x in child if x.startswith("DYNAMIC LOCATOR ")] == [
            "DYNAMIC LOCATOR source=83636b0db121544619ef5e60d92dcb76717f57e6f52ed217cff08db4a58d0285 restarts=0 zooms=4 currentAuthority=false transmitHeadersAllowed=false"
        ]
        tokens = " ".join(f"{k}={z[k]}" for k in (
            "point", "known", "high", "scoreAnchor", "zoom", "scoreHashes", "headers",
            "localEcho", "missing", "bodies", "transactions", "batches", "graph", "body"
        ))
        assert [x for x in child if x.startswith("DYNAMIC ACQUIRED ")] == [
            f"DYNAMIC ACQUIRED {tokens} currentAdmission=false archiveStateApplied=false PID {case['proc'].pid}"
        ]
        assert not any(x.startswith("DYNAMIC REFUSED ") or any(flag in x for flag in (
            "currentAdmission=true", "archiveStateApplied=true", "currentAuthority=true",
            "transmitHeadersAllowed=true",
        )) for x in child)
        observed = [observed_event(line)[0] for line in child if line.startswith("EVENT ")]
        assert len(observed) == len(expected)
        assert all(all(x[k] == v for k, v in y.items() if k != "count")
                   for x, y in zip(observed, expected))
        assert _sha_file(case["home"] / "local-prefix.bin") == j["source_sha"]
        gate_lines = [line for line in child if line.startswith("BK004 HEALTHY ")]
        if held:
            assert gate_lines == [
                f"BK004 HEALTHY BARRIER reader={case['reader']} waiting=true",
                f"BK004 HEALTHY RELEASED reader={case['reader']}",
            ]
            assert child.index(gate_lines[0]) < child.index(gate_lines[1]) < next(
                i for i, line in enumerate(child) if line.startswith("EVENT ")
            )
        else:
            assert not gate_lines
        terminal_i, _ = wait_marker(
            rf"ARCHIVE PEER READER CONNECTION {n} CLOSED PID {provider.pid} pong=true "
            rf"rejected=false idle=true requests=26 responses=120 reader={case['reader']}"
        )
        # Independent sender/receiver raw equality in memory. Never write raw
        # frame values into the digest-only result; native local logs remain
        # disposable evidence for an independent reviewer.
        from_provider = {"send": [], "recv": []}
        for line in provider_lines():
            prefix = f"READ REQUEST {n} "
            if line.startswith(prefix):
                _, _, _, i, wire = line.split(" ", 4)
                assert int(i) == len(from_provider["send"])
                from_provider["send"].append(wire)
            prefix = f"READ RESPONSE {n} "
            if line.startswith(prefix):
                _, _, _, i, wire = line.split(" ", 4)
                assert int(i) == len(from_provider["recv"])
                from_provider["recv"].append(wire)
        assert from_provider["send"] == [r["wire_hex"] for r in observed if r["direction"] == "send"]
        assert from_provider["recv"] == [r["wire_hex"] for r in observed if r["direction"] == "recv"]
        assert f"ARCHIVE PEER PROTOCOL {n} {case['version']} accepted=true" in provider_lines()
        assert not any(line.startswith(f"ARCHIVE PEER READER INTERRUPTED {n} ") for line in provider_lines())
        frame_digest = _json_digest([{k: row[k] for k in (
            "direction", "field", "request_id", "response_id", "wire_sha256", "wire_bytes"
        )} for row in observed])
        archive_unchanged()
        return terminal_i, dict(
            case="held_healthy" if held else "fresh_full_reconnect",
            provider_index=n, reader=case["reader"], protocol=case["version"],
            full_archive_frames=146, actual_requests=26, actual_responses=120,
            exact_independent_corpus=True, sender_receiver_bytes_match=True,
            archive_frame_digest=frame_digest, proof_state_files_unchanged=43,
        )

    primary_failure = None
    try:
        archive_unchanged()
        healthy = launch(0, "held_requester", version=11, reader=17)
        ready0 = accept_and_ready(healthy)
        wait_child_marker(healthy, r"BK004 HEALTHY BARRIER reader=17 waiting=true")
        assert not any(line.startswith("EVENT ") for line in healthy["out"].read_text().splitlines())
        # Route 1 is the real local zero-byte connection with synthetic typed
        # setup failure. The only allowed setup_probe is the separately frozen
        # finite helper, with original provider terminal and remote EOF/reset proof.
        injected = setup_probe(ctx, healthy, sibling_index=0, fault_index=1)
        assert injected["typed_setup_failure_injected"] is True
        assert injected["natural_host_resource_failure"] is False
        assert injected["client_bytes_sent"] == 0
        assert injected["successful_archive_frames"] == 0
        assert injected["failure_side_archive_requests"] == injected["failure_side_queued_responses"] == 0
        assert injected["healthy_held_through_fault"] is True
        assert injected["observed_peer_close"] in ("eof", "reset_or_abort")
        accept1, _ = wait_marker(r"ARCHIVE PEER TRANSPORT ACCEPT 1 active=2")
        interrupted1, _ = wait_marker(
            r"ARCHIVE PEER READER INTERRUPTED 1 reason=h2-setup pong=false idle=true requests=0 queuedResponses=0"
        )
        assert ready0 < accept1 < interrupted1
        assert provider_err.read_text().splitlines() == SETUP_STDERR
        partial_failure_absent(1)
        archive_unchanged()
        outcomes[1] = dict(**injected, case="typed_injected_h2_setup_failure",
                           full_archive_frames=0, proof_state_files_unchanged=43)

        assert healthy["proc"].poll() is None and provider.poll() is None
        release = healthy["home"] / "BK004-RELEASE"
        assert not release.exists()
        with release.open("xb") as f:
            f.write(b"A")
        closed0, outcomes[0] = normal_read(healthy, held=True)
        assert interrupted1 < closed0

        fresh = launch(2, "reconnect_requester", version=10, reader=18)
        ready2 = accept_and_ready(fresh)
        closed2, outcomes[2] = normal_read(fresh, held=False)
        assert closed0 < ready2 < closed2
        assert outcomes[0]["archive_frame_digest"] == outcomes[2]["archive_frame_digest"]

        # Ten short existing p0 refusals fill the unchanged finite accept lifecycle
        # only. Never report these as ten new protocol capabilities.
        for index in range(3, 13):
            fill = launch(index, "negative")
            assert fill["proc"].wait(timeout=25) == 0
            assert fill["err"].read_bytes() == b""
            assert fill["out"].read_text().splitlines() == [
                "NEGATIVE VERSION REFUSED mode=p0 code=3 archivalFrames=0"
            ]
            ai, _ = wait_marker(rf"ARCHIVE PEER TRANSPORT ACCEPT {index} active=1")
            ri, _ = wait_marker(rf"ARCHIVE PEER READER REFUSED {index} archivalFrames=0")
            assert ai < ri
            partial_failure_absent(index)
            assert not any(line.startswith(f"ARCHIVE PEER READER INTERRUPTED {index} ") for line in provider_lines())
            archive_unchanged()
            outcomes[index] = dict(case="lifecycle_bookkeeping_refusal", provider_index=index,
                                   full_archive_frames=0, proof_state_files_unchanged=43)

        assert provider.wait(timeout=45) == 0
        assert provider_err.read_text().splitlines() == SETUP_STDERR
        lines = provider_lines()
        assert lines.count(f"ARCHIVE PEER READER CLOSED PID {provider.pid} archivalOnly=true currentAdmission=false") == 1
        accepts = [(int(m[1]), int(m[2])) for line in lines
                   if (m := re.fullmatch(r"ARCHIVE PEER TRANSPORT ACCEPT (\d+) active=(1|2)", line))]
        assert accepts == [(0, 1), (1, 2)] + [(n, 1) for n in range(2, 13)]
        terminal_rx = re.compile(
            r"ARCHIVE PEER READER (?:CONNECTION (\d+) CLOSED |INTERRUPTED (\d+) |REFUSED (\d+) )"
        )
        terminals = [int(next(x for x in m.groups() if x is not None))
                     for line in lines if (m := terminal_rx.match(line))]
        assert terminals == [1, 0] + list(range(2, 13))
        assert set(outcomes) == set(range(13))
        archive_unchanged()
        assert disk_checks == contract["expected_totals"]["exact_disk_rechecks"] == 15

        # This record is obtainable only by an actual authorized run; no current
        # expected value is written by the draft. It carries no PIDs, endpoint,
        # raw fixture bytes, actual raw logs or absolute paths.
        return dict(
            assignment="BK-IVY-RECONCILE-005", mode="typed_setup_failure_actual_local_fixture",
            review_base_main=MAIN_REF, dependency_head=DEPENDENCY_HEAD,
            actual_socket_execution=True, actual_natural_os_setup_failure=False,
            distinct_accepted_connections=13, maximum_accounted_active=2,
            active_two_is_one_healthy_h2_session_plus_failed_setup_reservation=True,
            successful_full_readers=2, successful_archive_frames=292,
            injected_setup_failures=1, bookkeeping_pre_pong_refusals=10,
            archive_proof_state_files_unchanged=43, actual_disk_rechecks=disk_checks,
            proof_hash_manifest_digest=_json_digest(ph), state_hash_manifest_digest=_json_digest(sh),
            build_receipt_digest=_json_digest(ctx["reviewed_fresh_build_receipt"]),
            requester_terminal_order=terminals,
            cases=[outcomes[i] for i in range(13)],
            live_current_authority=False, public_network=False,
        )
    except BaseException as exc:
        # Retain the original failure even when one or more cleanup operations
        # also fail. With successful cleanup the bare raise propagates unchanged.
        primary_failure = exc
        raise
    finally:
        # Only exact handles registered above are cleanup targets. A reserved
        # record without a successfully created child has nothing to stop.
        # The original outer harness owns producer/provider cleanup.
        cleanup_failures = []
        for child in owned:
            proc = child["proc"]
            if proc is None:
                continue
            try:
                stop(proc)
                if proc.poll() is None:
                    raise RuntimeError("owned fixture child still running after stop")
            except BaseException as exc:
                cleanup_failures.append(exc)
        # The isolation check is independently attempted after all child stops,
        # regardless of earlier stop failures.
        try:
            check()
        except BaseException as exc:
            cleanup_failures.append(exc)
        if cleanup_failures:
            if primary_failure is not None:
                raise BaseExceptionGroup("BK005 fixture and cleanup failures",
                                         [primary_failure, *cleanup_failures]) from None
            raise BaseExceptionGroup("BK005 owned-child cleanup failed", cleanup_failures)


if __name__ == "__main__":
    raise SystemExit("Source-only review draft. No standalone fixture or socket execution.")
