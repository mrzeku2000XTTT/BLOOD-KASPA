"""Source-only evidence39 delta for the frozen joint RPC contract.

Not a launcher. It does not replace evidence39/verify.py or runner41/run_once.py,
does not open a socket, and does not start a process. launch() always refuses.
Stream checks compare caller-supplied frames with frozen PR 233 contract rows.
The roster frame is not pinned bytes: it has to come back from the existing
dual.inspect_peer. Tests stay unrun. Runtime stays HOLD.
"""
import hashlib
import json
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


def bind_contract(contract):
    frozen = json.loads(frozen_contract_bytes())
    if contract != frozen:
        raise AssertionError("contract identity")
    return frozen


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
    contract = bind_contract(contract)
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
    contract = bind_contract(contract)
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
    contract = bind_contract(contract)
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


# Copied from in-tree node-genesis-dual-service/FIXTURES.json sha
# a92bf824160d8f80e26f460189cb2b06000c9bd6f7dcb492b245f3a09c918c1e.
# The validator does not open that file.
PEER_QUERY = "a80663c23f00"
PEER_EMPTY = "a80663ca3f00"
ORDINARY_FIXED = (
    ('ping', '824400', '8a4400'),
    ('network', 'a80601ca3e00', 'a80601d23e090a07746573746e6574'),
    ('info', 'a80602ba4200', 'a80602c2421f1a1b426c6f6f6420302e31302067656e657369732d6f6e6c79206c61626001'),
    ('server_info', 'a80603a24400', 'a80603aa44291a1b426c6f6f6420302e31302067656e657369732d6f6e6c79206c6162220a746573746e65742d3130'),
    ('sync_status', 'a80604b24400', 'a80604ba4400'),
    ('count', 'a80605ca4000', 'a80605d24000'),
    ('sink', 'a80606a23f00', 'a80606aa3f420a4066383936613330333438373362653137333966633433353932333638393966643364363564326263393466393738306466306430646133656231636334333730'),
    ('sink_score', 'a80607f24100', 'a80607fa4100'),
    ('genesis_header', 'a806088a40420a4066383936613330333438373362653137333966633433353932333638393966643364363564326263393466393738306466306430646133656231636334333730', 'a806089240e4021ae1020ade021a40313733343134303861353732343535363530346466346436636635313563626662623232303433306463343531633734336332326435653931313732306332612240303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030302a403534346562333134326330303066306164326337366163343166343232326162626162616265643833306565616665653462366463353662353264356361633030b6f78bfbc52f38fffffff30140828b055201307240303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030307a4066383936613330333438373362653137333966633433353932333638393966643364363564326263393466393738306466306430646133656231636334333730'),
    ('genesis_coinbase', 'a806098a40440a40663839366133303334383733626531373339666334333539323336383939666433643635643262633934663937383064663064306461336562316363343337301801', 'a806099240d4031ad1030ade021a40313733343134303861353732343535363530346466346436636635313563626662623232303433306463343531633734336332326435653931313732306332612240303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030302a403534346562333134326330303066306164326337366163343166343232326162626162616265643833306565616665653462366463353662353264356361633030b6f78bfbc52f38fffffff30140828b055201307240303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030307a4066383936613330333438373362653137333966633433353932333638393966643364363564326263393466393738306466306430646133656231636334333730126e2a28303130303030303030303030303030303030303030303030303030303030303030303030303030304242303030303030303030303030303030303030653166353035303030303030303030303030303130303662363137333730363132643734363537333734366536353734'),
    ('unknown_block', 'a8060a8a40420a4030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030303030', 'a8060a924021c23e1e0a1c4e6f2061757468656e74696361746564206c6f63616c20626c6f636b'),
    ('dag_info', 'a8060bda4000', 'a8060be240aa020a106b617370612d746573746e65742d313022406638393661333033343837336265313733396663343335393233363839396664336436356432626339346639373830646630643064613365623163633433373029400000200000f04030b6f78bfbc52f3a4066383936613330333438373362653137333966633433353932333638393966643364363564326263393466393738306466306430646133656231636334333730424066383936613330333438373362653137333966633433353932333638393966643364363564326263393466393738306466306430646133656231636334333730524066383936613330333438373362653137333966633433353932333638393966643364363564326263393466393738306466306430646133656231636334333730'),
    ('subnetwork_unimplemented', 'a8060c9a402a0a2830303030303030303030303030303030303030303030303030303030303030303030303030303030', 'a8060ca24014c23e110a0f4e6f7420696d706c656d656e746564'),
)

PREFLIGHT_12 = (
    "missing", "missing-rpc", "wildcard", "public-rpc", "ipv6", "localhost",
    "privileged", "same-port", "overflow", "extra-option", "swapped-options", "no-stop-authorization",
)
LEGACY_7 = (
    ("exchange", "11", None),
    ("exchange", "10", "recover"),
    ("exchange", "11", None),
    ("exchange", "11", "client-10"),
    ("exchange", "10", "client-11"),
    ("prepeer-probe", "11", None),
    ("prepeer-deny", "10", None),
)


def grpc_frame(payload):
    payload = as_bytes(payload)
    if len(payload) > 4096:
        raise AssertionError("frame size")
    return b"\x00" + len(payload).to_bytes(4, "big") + payload


def grpc_body(parts):
    return b"".join(grpc_frame(part) for part in parts)


def grpc_frames(body):
    body = as_bytes(body)
    out = []
    at = 0
    while at < len(body):
        if len(body) - at < 5 or body[at] != 0:
            raise AssertionError("frame")
        size = int.from_bytes(body[at + 1:at + 5], "big")
        if size > 4096 or at + 5 + size > len(body):
            raise AssertionError("frame")
        out.append(body[at + 5:at + 5 + size])
        at += 5 + size
    return out


def status_follows_frames(headers, body, code):
    headers = as_bytes(headers)
    body = as_bytes(body)
    if b"grpc-status" in body.lower():
        raise AssertionError("status inside frames")
    lines = [line for line in headers.splitlines() if line.strip()]
    if not lines:
        raise AssertionError("headers")
    found = []
    for index, line in enumerate(lines):
        key, sep, _value = line.partition(b":")
        if sep and key.strip(b" \t").lower() == b"grpc-status":
            found.append(index)
    if found != [len(lines) - 1]:
        raise AssertionError("status does not follow frames")
    one_status(headers, code)


def bind_query_receipt(receipt, status):
    if not isinstance(receipt, dict):
        raise AssertionError("receipt")
    for key in ("pid", "frames", "digest", "request", "headers", "response", "request_frames"):
        if key not in receipt:
            raise AssertionError("missing " + key)
    pid = receipt["pid"]
    if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 0:
        raise AssertionError("pid")
    response = as_bytes(receipt["response"])
    request = as_bytes(receipt["request"])
    request_frames = [as_bytes(part) for part in receipt["request_frames"]]
    if hashlib.sha256(response).hexdigest() != receipt["digest"]:
        raise AssertionError("digest")
    if request != grpc_body(request_frames):
        raise AssertionError("request artifact")
    parsed = grpc_frames(response)
    if [as_bytes(frame) for frame in receipt["frames"]] != parsed:
        raise AssertionError("frames")
    status_follows_frames(receipt["headers"], response, status)
    return parsed


def _ordinary_pairs():
    if len(ORDINARY_FIXED) != 13:
        raise AssertionError("fixed 13")
    return [(bytes.fromhex(req), bytes.fromhex(resp)) for _name, req, resp in ORDINARY_FIXED]


def serve_ordered(contract):
    """Every one of the 36 encounters uses exactly two RPC slots."""
    contract = bind_contract(contract)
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
    empty = contract["post_peer_stream"]["requests"][0]
    if empty["name"] != "roster-empty" or bytes(empty["response"]) != bytes.fromhex(PEER_EMPTY):
        raise AssertionError("post empty")
    rows = []
    terminals = contract["terminal_services"]
    for protocol in counts["protocols"]:
        rows.append(dict(name="prepeer-retained-1102", protocol=protocol, kind="prepeer-then-active", slots=2, slot_roles=("prepeer-terminal", "ordinary-active")))
        no_index = terminals["prepeer_no_index_only"]
        true_profile = terminals["active_true_profile"]
        nonempty = terminals["active_nonempty_no_index"]
        malformed = terminals["active_malformed_getconnections"]
        if len(no_index) != 5 or len(nonempty) != 5 or len(malformed) != 5:
            raise AssertionError("active terminals")
        for case in no_index:
            if case["response_frames"] != 0 or case["grpc_status"] != 12 or case["grpc_status_count"] != 1 or case["per_message_trailers"] is not False:
                raise AssertionError("prepeer no-index")
            rows.append(dict(name="prepeer-no-index-%s" % case["field"], protocol=protocol, kind="prepeer-then-active", slots=2, slot_roles=("prepeer-terminal", "ordinary-active"), request=bytes(case["request"]), status=12))
        if true_profile["response_frames"] != 0 or true_profile["grpc_status"] != 12 or true_profile["per_message_trailers"] is not False:
            raise AssertionError("true profile")
        rows.append(dict(name="active-true-profile", protocol=protocol, kind="active-then-post-empty", slots=2, slot_roles=("active-terminal", "post-empty-roster"), request=bytes(true_profile["request"]), status=12))
        for case in nonempty:
            if case["response_frames"] != 0 or case["grpc_status"] != 12 or case["per_message_trailers"] is not False:
                raise AssertionError("nonempty")
            rows.append(dict(name="active-nonempty-%s" % case["field"], protocol=protocol, kind="active-then-post-empty", slots=2, slot_roles=("active-terminal", "post-empty-roster"), request=bytes(case["request"]), status=12))
        for case in malformed:
            if case["response_frames"] != 0 or case["grpc_status"] != 3 or case["per_message_trailers"] is not False:
                raise AssertionError("malformed")
            rows.append(dict(name="active-malformed", protocol=protocol, kind="active-then-post-empty", slots=2, slot_roles=("active-terminal", "post-empty-roster"), request=bytes(case["request"]), status=3))
        rows.append(dict(name="peer-first-active15-post12", protocol=protocol, kind="peer-first", slots=2, slot_roles=("active-positive", "post-12")))
    if len(rows) != 36 or counts["new_services"] != 36:
        raise AssertionError("new services")
    for row in rows:
        if row["slots"] != 2 or len(row["slot_roles"]) != 2:
            raise AssertionError("two slots")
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


def service_plan(contract):
    return serve_ordered(contract)


def _lifecycle(observation, protocol):
    if observation is None:
        raise RuntimeError("HOLD: lifecycle was not observed")
    slots = observation.get("slots")
    if not isinstance(slots, list) or len(slots) != 2 or observation.get("third_slot") is not False:
        raise AssertionError("third RPC slot")
    if observation.get("slot2_opened_after_slot1_closed") is not True:
        raise AssertionError("slot transition")
    if str(observation.get("protocol")) != str(protocol):
        raise AssertionError("protocol")
    server_pid = observation.get("server_pid")
    if not isinstance(server_pid, int) or isinstance(server_pid, bool) or server_pid <= 0:
        raise AssertionError("server pid")
    markers = observation.get("markers")
    if not isinstance(markers, (list, tuple)):
        raise AssertionError("markers")
    pid = str(server_pid)
    needed = (
        "PEER ACTIVE protocol=%s pong=1 PID %s" % (protocol, pid),
        "PEER CLOSED protocol=%s pong=1 PID %s" % (protocol, pid),
        "NODE CLOSED unchanged_checkpoint=true PID %s" % pid,
    )
    for line in needed:
        if line not in markers:
            raise AssertionError("lifecycle")
    if observation.get("checkpoint_unchanged") is not True:
        raise AssertionError("checkpoint")
    return slots


def _check_ordinary_active(receipt, inspect_peer, protoc, protocol):
    frames = bind_query_receipt(receipt, 0)
    pairs = _ordinary_pairs()
    requests = [as_bytes(part) for part in receipt["request_frames"]]
    expected_requests = [req for req, _resp in pairs] + [bytes.fromhex(PEER_QUERY)]
    if requests != expected_requests or frames[:-1] != [resp for _req, resp in pairs] or len(frames) != 14:
        raise AssertionError("ordinary active")
    if inspect_peer is None or protoc is None:
        raise RuntimeError("HOLD: dual.inspect_peer was not supplied; roster bytes stay unpinned")
    peer = inspect_peer(protoc, frames[-1], "native", int(protocol))
    if not isinstance(peer, dict) or peer.get("decoded_with_independent_protoc") is not True:
        raise AssertionError("inspect_peer")
    if peer.get("advertised_protocol") != int(protocol) or peer.get("user_agent") != "/BloodDualClient:0.0.22/" or peer.get("address_omitted") is not True:
        raise AssertionError("native roster")
    return peer


def _check_post_empty(receipt):
    frames = bind_query_receipt(receipt, 0)
    if frames != [bytes.fromhex(PEER_EMPTY)]:
        raise AssertionError("post empty")
    if [as_bytes(part) for part in receipt["request_frames"]] != [bytes.fromhex(PEER_QUERY)]:
        raise AssertionError("post empty request")


def _check_zero_terminal(contract, spec, receipt):
    frames = bind_query_receipt(receipt, spec["status"])
    if frames != []:
        raise AssertionError("zero frames")
    if [as_bytes(part) for part in receipt["request_frames"]] != [spec["request"]]:
        raise AssertionError("terminal request")
    match_zero_frame(receipt["headers"], frames, spec["request"], {
        "request": list(spec["request"]),
        "response_frames": 0,
        "grpc_status": spec["status"],
        "grpc_status_count": 1,
        "per_message_trailers": False,
    })


def _check_retained(contract, receipt):
    spec = contract["terminal_services"]["prepeer_retained_then_1102"]
    frames = bind_query_receipt(receipt, 12)
    requests = [bytes(row["request"]) for row in spec["first"]]
    terminal = bytes(spec["terminal_request"])
    if [as_bytes(part) for part in receipt["request_frames"]] != requests + [terminal]:
        raise AssertionError("prepeer requests")
    prepeer_retained(receipt["headers"], frames, contract, requests, terminal)


def check_encounter(contract, spec, observation, inspect_peer=None, protoc=None):
    contract = bind_contract(contract)
    if spec.get("slots") != 2 or len(spec.get("slot_roles", ())) != 2:
        raise AssertionError("two slots")
    slots = _lifecycle(observation, spec["protocol"])
    kind = spec["kind"]
    if kind == "prepeer-then-active":
        if spec["name"] == "prepeer-retained-1102":
            _check_retained(contract, slots[0])
        else:
            _check_zero_terminal(contract, spec, slots[0])
        _check_ordinary_active(slots[1], inspect_peer, protoc, spec["protocol"])
    elif kind == "active-then-post-empty":
        _check_zero_terminal(contract, spec, slots[0])
        _check_post_empty(slots[1])
    elif kind == "peer-first":
        first = bind_query_receipt(slots[0], 0)
        second = bind_query_receipt(slots[1], 0)
        positive_active(slots[0]["headers"], first, contract, inspect_peer, protoc, spec["protocol"], slots[0]["request_frames"])
        post_peer(slots[1]["headers"], second, contract, slots[1]["request_frames"])
    else:
        raise AssertionError("kind")


def observe_prior(contract, observed):
    contract = bind_contract(contract)
    if not isinstance(observed, dict):
        raise RuntimeError("HOLD: old 35 services, 12 preflight, and cleanup were not observed")
    legacy = observed.get("legacy")
    timing = observed.get("timing")
    missing = observed.get("missing_method")
    daa = observed.get("daa")
    preflight = observed.get("preflight")
    cleanup = observed.get("cleanup")
    if not all(isinstance(item, list) for item in (legacy, timing, missing, daa, preflight)):
        raise AssertionError("old rows")
    if len(legacy) != 7 or [ (row.get("kind"), str(row.get("protocol")), row.get("mode")) for row in legacy ] != [(a, b, c) for a, b, c in LEGACY_7]:
        raise AssertionError("legacy 7")
    for row in legacy:
        if row.get("pong") is not True or row.get("third_rpc_opened") is not False or not isinstance(row.get("pid"), int):
            raise AssertionError("legacy observation")
    if len(timing) != 2 or [(row.get("case"), str(row.get("protocol"))) for row in timing] != [("partial-preface-stall", "11"), ("paused-late-peer", "10")]:
        raise AssertionError("timing")
    for row in timing:
        if row.get("failed_stopped_clean") is not True or row.get("third_rpc_opened") is not False or row.get("peer_protocol_bytes") != 0:
            raise AssertionError("timing observation")
    labels = contract["preserved_regression"]["missing_method_labels"]
    expected_missing = [(protocol, phase, label) for protocol in ("10", "11") for phase in ("prepeer", "active") for label in labels]
    got_missing = [(str(row.get("protocol")), row.get("phase"), row.get("label")) for row in missing]
    if got_missing != expected_missing:
        raise AssertionError("missing method")
    for row in missing:
        if row.get("grpc_status") != 3 or row.get("frames") not in ([], b"") or row.get("third_rpc_opened") is not False:
            raise AssertionError("missing status")
        if "headers" in row:
            one_status(row["headers"], 3)
    if len(daa) != 18:
        raise AssertionError("daa 18")
    for row in daa:
        if row.get("malformed") is True and row.get("grpc_status") != 3:
            raise AssertionError("daa malformed")
        if not isinstance(row.get("pid"), int) or row.get("third_rpc_opened") is not False:
            raise AssertionError("daa observation")
    if len(preflight) != 12 or [row.get("name") for row in preflight] != list(PREFLIGHT_12):
        raise AssertionError("preflight 12")
    for row in preflight:
        if row.get("returncode") != 2 or row.get("stdout") not in ("", b""):
            raise AssertionError("preflight observation")
    if not isinstance(cleanup, dict) or [key for key in CLEANUP if cleanup.get(key) is not True]:
        raise AssertionError("cleanup")
    if contract["receipt_requirements"]["cleanup"] != CLEANUP:
        raise AssertionError("cleanup keys")
    return {"checked": True, "executed_by_package": False, "runtime": "HOLD"}


def old_regression(contract, observed=None):
    contract = bind_contract(contract)
    reg = contract["preserved_regression"]
    counts = contract["service_counts"]["previous_breakdown"]
    if reg["legacy_service_runs"] != 7 or reg["daa_service_runs"] != 18 or sum(counts.values()) != 35:
        raise AssertionError("old 35")
    if counts != {"legacy": 7, "timing": 2, "missing_method": 8, "daa": 18}:
        raise AssertionError("old breakdown")
    if contract["service_counts"]["preflight_refusals"] != 12:
        raise AssertionError("preflight")
    if observed is None:
        raise RuntimeError("HOLD: old 35 services, 12 preflight, and cleanup were not observed")
    return observe_prior(contract, observed)


def attach(contract, observation, inspect_peer=None, protoc=None):
    """Conditional source check. Missing observations HOLD. This does not launch."""
    contract = bind_contract(contract)
    if not isinstance(observation, dict) or "encounters" not in observation:
        raise RuntimeError("HOLD: missing inputs and isolation")
    plan = serve_ordered(contract)
    encounters = observation["encounters"]
    if not isinstance(encounters, list) or len(encounters) != len(plan):
        raise AssertionError("encounters")
    for spec, item in zip(plan, encounters):
        if item.get("name") != spec["name"] or str(item.get("protocol")) != str(spec["protocol"]):
            raise AssertionError("encounter order")
        check_encounter(contract, spec, item, inspect_peer, protoc)
    if "prior" not in observation:
        raise RuntimeError("HOLD: old 35 services, 12 preflight, and cleanup were not observed")
    observe_prior(contract, observation["prior"])
    return {"checked": len(plan), "slots_each": 2, "executed_by_package": False, "runtime": "HOLD"}


def review_surface(contract):
    contract = bind_contract(contract)
    if contract.get("execution") is not False or contract.get("tests") != "UNRUN" or contract.get("runtime") != "HOLD":
        raise AssertionError("frozen execution flag")
    plan = serve_ordered(contract)
    if len(plan) != 36 or any(row["slots"] != 2 for row in plan):
        raise AssertionError("two slots")
    return {"services": len(plan), "slots_each": 2, "regression": "HOLD", "launch": False}

