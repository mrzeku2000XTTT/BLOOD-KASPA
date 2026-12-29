"""Source-only evidence39 delta for the frozen joint RPC contract.

Not a launcher. It does not replace evidence39/verify.py or runner41/run_once.py,
does not open a socket, and does not start a process. launch() always refuses.
Stream checks compare caller-supplied frames with frozen PR 233 contract rows.
The roster frame is not pinned bytes: it has to come back from the existing
dual.inspect_peer. Tests stay unrun. Runtime stays HOLD.
"""
import hashlib
import re
from pathlib import Path

CAP = 16
SLOTS = 2
EVIDENCE_SHA256 = "450782e1bdb45e0dfe14c84c79a849b409fa1f7f43a5c16e3f744b70b4d47aef"
RUNNER_SHA256 = "2271de78b4a104f0547654e597d687ba724d3756aacf84c4f873a5f8aee73633"
CONTRACT_SHA256 = "7296c7985e0def26e8bce5993ded3e52ddfce210512754a39162d4bb20c19fb1"
ENTRY_SHA256 = "f2186b9cdaa9dc3bbd0d50f5b493cd063f8e405315dd17f9a3abc4987642a7fe"
PR229_HEAD = "d1bdb714f81842eff8a8a060a895dd5f7da19414"
PR233_HEAD = "5d9d027b863d5328885d1c752274ea762a847b53"
CLEANUP = [
    "occupied_rpc_clean_refusal",
    "real_sigkill_and_explicit_recovery",
    "normal_dirty_refusal",
    "non_lifecycle_files_unchanged",
    "both fixture copies rehashed",
    "no preexisting receipt symlink",
]


def launch(*_args, **_kwargs):
    raise RuntimeError("HOLD: missing inputs and isolation; this delta is not a launcher")


def frozen_contract_bytes():
    raw = (Path(__file__).resolve().parent / "FROZEN-CONTRACT.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != CONTRACT_SHA256:
        raise AssertionError("frozen contract pin")
    return raw


def one_status(header, code):
    if not isinstance(header, (bytes, bytearray)):
        raise AssertionError("header bytes")
    if not isinstance(code, int) or code < 0 or code > 99:
        raise AssertionError("status code")
    rows = []
    for line in bytes(header).splitlines():
        key, sep, _value = line.partition(b":")
        if sep and key.strip(b" \t").lower() == b"grpc-status":
            rows.append(line)
    if len(rows) != 1:
        raise AssertionError("status count")
    pattern = rb"(?i)grpc-status:[ \t]*%d[ \t]*" % code
    if re.fullmatch(pattern, rows[0]) is None:
        raise AssertionError("status value")


def as_bytes(value):
    if isinstance(value, bytes):
        return value
    if isinstance(value, bytearray):
        return bytes(value)
    if isinstance(value, list) and all(isinstance(x, int) and 0 <= x <= 255 for x in value):
        return bytes(value)
    raise AssertionError("frame bytes")


def expected_response(row):
    response = row["response"]
    if isinstance(response, dict):
        if response.get("pinned_bytes") is False and response.get("checker") == "dual.inspect_peer":
            return None
        raise AssertionError("roster marker")
    return bytes(response)


def same(got, want):
    return as_bytes(got) == as_bytes(want)


def rpc_call_disposition(index):
    """entry.blood rejects when calls >= 16 before the increment. Call 17 is status 8."""
    if not isinstance(index, int) or index < 1:
        raise AssertionError("call index")
    if index > CAP:
        return 8
    return None


def claim_slot(used):
    if not isinstance(used, int) or used < 0:
        raise AssertionError("slots")
    if used >= SLOTS:
        raise AssertionError("third RPC slot")
    return used + 1


def handler_rules(contract):
    handler = contract["handler"]
    if handler["cap_requests_per_stream"] != CAP or handler["positive_active_requests"] != 15:
        raise AssertionError("cap")
    if handler["slots"] != SLOTS or handler["third_rpc_slot"] is not False:
        raise AssertionError("slots")
    if handler["fake_profile"] is not False or handler["fake_utxo_index"] is not False:
        raise AssertionError("fake route")
    if handler["message_grpc_status"] != 0 or handler["malformed_grpc_status"] != 3:
        raise AssertionError("status map")
    if handler["unsupported_grpc_status"] != 12 or handler["resource_exhausted_grpc_status"] != 8:
        raise AssertionError("status map")
    if "one grpc-status" not in handler["status_trailer"] or "no per-message trailer" not in handler["status_trailer"]:
        raise AssertionError("trailer rule")
    if rpc_call_disposition(16) is not None or rpc_call_disposition(17) != 8:
        raise AssertionError("cap boundary")


def positive_active(header, frames, contract, inspect_peer, protoc, protocol, requests):
    rows = contract["active_positive_stream"]
    receipt = contract["active_positive_receipt"]
    handler_rules(contract)
    if len(rows) != 15 or len(frames) != 15 or len(requests) != 15 or receipt["frames"] != 15:
        raise AssertionError("active frames")
    if receipt["grpc_status_count"] != 1 or receipt["grpc_status"] != 0 or receipt["per_message_trailers"] is not False:
        raise AssertionError("active receipt")
    if receipt["exact_frames"] != 14 or receipt["dynamic_roster_frame"] != 15:
        raise AssertionError("roster receipt")
    one_status(header, 0)
    dynamic = None
    exact = 0
    for index, row in enumerate(rows):
        if rpc_call_disposition(index + 1) is not None:
            raise AssertionError("cap")
        if not same(requests[index], row["request"]):
            raise AssertionError(row["name"] + " request")
        want = expected_response(row)
        if want is None:
            if dynamic is not None:
                raise AssertionError("one roster")
            dynamic = index
            if isinstance(frames[index], list):
                raise AssertionError("roster is not pinned bytes")
        else:
            if not same(frames[index], want):
                raise AssertionError(row["name"])
            exact += 1
    if dynamic != 14 or exact != 14:
        raise AssertionError("roster position")
    if inspect_peer is None or protoc is None:
        raise RuntimeError("HOLD: dual.inspect_peer was not supplied; roster bytes stay unpinned")
    peer = inspect_peer(protoc, as_bytes(frames[14]), "native", int(protocol))
    if not isinstance(peer, dict) or peer.get("decoded_with_independent_protoc") is not True:
        raise AssertionError("inspect_peer")
    if int(protocol) not in (10, 11) or peer.get("advertised_protocol") != int(protocol):
        raise AssertionError("protocol")
    if peer.get("user_agent") != "/BloodDualClient:0.0.22/" or peer.get("address_omitted") is not True:
        raise AssertionError("native roster")
    return peer


def post_peer(header, frames, contract, requests):
    rows = contract["post_peer_stream"]["requests"]
    receipt = contract["post_peer_stream"]["receipt"]
    if len(rows) != 12 or len(frames) != 12 or len(requests) != 12 or receipt["frames"] != 12:
        raise AssertionError("post frames")
    if receipt["grpc_status_count"] != 1 or receipt["grpc_status"] != 0 or receipt["per_message_trailers"] is not False:
        raise AssertionError("post receipt")
    one_status(header, 0)
    for index, (row, frame, request) in enumerate(zip(rows, frames, requests)):
        if rpc_call_disposition(index + 1) is not None:
            raise AssertionError("cap")
        want = expected_response(row)
        if want is None or not same(frame, want) or not same(request, row["request"]):
            raise AssertionError(row["name"])


def prepeer_retained(header, frames, contract, requests, terminal_request):
    spec = contract["terminal_services"]["prepeer_retained_then_1102"]
    receipt = spec["receipt"]
    if len(frames) != 2 or len(requests) != 2 or spec["response_frames_before_terminal"] != 2:
        raise AssertionError("prepeer frames")
    if receipt["frames_before_status"] != 2 or receipt["frames_after_status"] != 0:
        raise AssertionError("prepeer receipt")
    if receipt["grpc_status_count"] != 1 or receipt["grpc_status"] != 12 or spec["terminal_status"] != 12:
        raise AssertionError("prepeer status")
    if receipt["per_message_trailers"] is not False:
        raise AssertionError("prepeer trailer")
    one_status(header, 12)
    for frame, request, row in zip(frames, requests, spec["first"]):
        if not same(frame, row["response"]) or not same(request, row["request"]):
            raise AssertionError("prepeer reply")
    if not same(terminal_request, spec["terminal_request"]):
        raise AssertionError("1102 request")
    if claim_slot(claim_slot(0)) != 2:
        raise AssertionError("slots")


def zero_frame_terminal(header, frames, code):
    if frames is None or len(frames) != 0:
        raise AssertionError("zero frames")
    if code not in (3, 12):
        raise AssertionError("terminal code")
    one_status(header, code)


def match_zero_frame(header, frames, request, case):
    if case["response_frames"] != 0 or case["grpc_status_count"] != 1 or case["per_message_trailers"] is not False:
        raise AssertionError("terminal shape")
    if not same(request, case["request"]):
        raise AssertionError("terminal request")
    zero_frame_terminal(header, frames, case["grpc_status"])


def service_plan(contract):
    handler_rules(contract)
    counts = contract["service_counts"]
    per = counts["per_protocol"]
    if counts["slots"] != SLOTS or counts["third_rpc_slot"] is not False:
        raise AssertionError("slots")
    if counts["previous_services"] != 35 or counts["preflight_refusals"] != 12:
        raise AssertionError("old guard")
    if counts["new_services_are_separate_from_previous_35_and_preflight_12"] is not True:
        raise AssertionError("overlap")
    if per["terminal_services"] != 17 or per["positive_active_post_encounter"] != 1:
        raise AssertionError("per protocol")
    if sum(per["terminal_breakdown"].values()) != 17:
        raise AssertionError("terminal breakdown")
    if counts["protocols"] != ["10", "11"]:
        raise AssertionError("protocols")
    rows = []
    terminals = contract["terminal_services"]
    for protocol in counts["protocols"]:
        rows.append(dict(name="prepeer-retained-1102", protocol=protocol, slots=2, frames=2, status=12))
        for case in terminals["prepeer_no_index_only"]:
            match_shape = case["response_frames"] == 0 and case["grpc_status"] == 12 and case["grpc_status_count"] == 1
            if not match_shape or case["per_message_trailers"] is not False:
                raise AssertionError("prepeer no-index")
            rows.append(dict(name="prepeer-no-index-%s" % case["field"], protocol=protocol, slots=1, frames=0, status=12, request=bytes(case["request"])))
        true_profile = terminals["active_true_profile"]
        nonempty = terminals["active_nonempty_no_index"]
        malformed = terminals["active_malformed_getconnections"]
        if len(terminals["prepeer_no_index_only"]) != 5 or len(nonempty) != 5 or len(malformed) != 5:
            raise AssertionError("active terminals")
        if true_profile["response_frames"] != 0 or true_profile["grpc_status"] != 12 or true_profile["per_message_trailers"] is not False:
            raise AssertionError("true profile")
        rows.append(dict(name="active-true-profile", protocol=protocol, slots=1, frames=0, status=12, request=bytes(true_profile["request"])))
        for case in nonempty:
            if case["response_frames"] != 0 or case["grpc_status"] != 12 or case["per_message_trailers"] is not False:
                raise AssertionError("nonempty")
            rows.append(dict(name="active-nonempty-%s" % case["field"], protocol=protocol, slots=1, frames=0, status=12, request=bytes(case["request"])))
        for case in malformed:
            if case["response_frames"] != 0 or case["grpc_status"] != 3 or case["per_message_trailers"] is not False:
                raise AssertionError("malformed")
            rows.append(dict(name="active-malformed", protocol=protocol, slots=1, frames=0, status=3, request=bytes(case["request"])))
        rows.append(dict(name="active-post", protocol=protocol, slots=2, frames=15, post_frames=12, status=0))
    if len(rows) != 36 or counts["new_services"] != 36:
        raise AssertionError("new services")
    seen = set()
    for row in rows:
        if row["slots"] > SLOTS or row["frames"] > CAP or row.get("post_frames", 0) > CAP:
            raise AssertionError("cap")
        if "request" in row:
            identity = (row["protocol"], row["name"], row["request"])
            if identity in seen:
                raise AssertionError("duplicate terminal")
            seen.add(identity)
    if claim_slot(claim_slot(0)) != 2:
        raise AssertionError("two slots")
    try:
        claim_slot(2)
    except AssertionError as exc:
        if str(exc) != "third RPC slot":
            raise
    else:
        raise AssertionError("third slot")
    return rows


def old_regression(contract):
    reg = contract["preserved_regression"]
    counts = contract["service_counts"]["previous_breakdown"]
    if reg["protocols"] != ["10", "11"] or reg["legacy_service_runs"] != 7 or reg["daa_service_runs"] != 18:
        raise AssertionError("old runs")
    if counts != {"legacy": 7, "timing": 2, "missing_method": 8, "daa": 18}:
        raise AssertionError("old breakdown")
    if sum(counts.values()) != 35:
        raise AssertionError("old 35")
    if reg["timing_refusals"] != ["partial-preface-stall", "paused-late-peer"]:
        raise AssertionError("timing")
    if reg["missing_method_labels"] != ["a80601", "a80600"] or reg["missing_method_grpc_status"] != 3:
        raise AssertionError("missing method")
    if reg["missing_method_is_not_1102"] is not True or reg["daa_malformed_grpc_status"] != 3:
        raise AssertionError("old status")
    if contract["service_counts"]["preflight_refusals"] != 12:
        raise AssertionError("preflight")
    if contract["receipt_requirements"]["cleanup"] != CLEANUP:
        raise AssertionError("cleanup")
    if contract["guards_preserved"] != [
        "assertion_enabled",
        "700MiB tmpfs",
        "660MiB stop",
        "two nested PID1 supervisors",
        "two fixture copies",
        "read-only parents",
        "no third RPC slot",
        "current_admission false",
    ]:
        raise AssertionError("guards")
    return {
        "status": "HOLD",
        "executed": False,
        "previous_services": 35,
        "preflight_refusals": 12,
        "cleanup": CLEANUP,
        "separate_from_new_36": True,
    }


def review_surface(contract):
    if contract.get("execution") is not False or contract.get("tests") != "UNRUN" or contract.get("runtime") != "HOLD":
        raise AssertionError("frozen execution flag")
    plan = service_plan(contract)
    guard = old_regression(contract)
    return {"services": len(plan), "regression": guard["status"], "launch": False}
