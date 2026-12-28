#!/usr/bin/env python3
"""Review-only comparator for *future* aggregate BK003 observations.

No fixture generation, process launch, socket, raw frame, or durable-state
read/write. Inputs are explicit public digest reference and the independently
collected, digest-only receipt. This checks equality, not evidence authenticity.
"""
from pathlib import Path
import argparse
import json

def ensure(cond, reason):
    if not cond:
        raise ValueError(reason)

EVENT_KEYS = ("direction", "field", "request_id", "response_id",
              "wire_sha256", "wire_bytes")

def events(rows, *, expected_count):
    ensure(isinstance(rows, list) and len(rows) == expected_count, "event count")
    output = []
    for row in rows:
        ensure(set(row) == set(EVENT_KEYS) or set(row) == set(EVENT_KEYS + ("count",)),
               "digest-only event record")
        output.append({k: row[k] for k in EVENT_KEYS})
    return output

def compare(reference, actual):
    ensure(reference["status"] == "SOURCE_DERIVED_UNEXECUTED",
           "unexpected reference status")
    ensure(actual["source_base"] == reference["base_commit"], "source base")
    ensure(actual["source_tree"] == reference["base_tree"], "source tree")
    ensure(actual["historical_only"] is True and actual["public_network"] is False
           and actual["current_admission"] is False
           and actual["current_state_write"] is False
           and actual["archive_state_applied"] is False, "archive-only scope")
    ensure(actual["upstream_app_frames"] == 459, "same-running upstream frame count")
    ensure(actual["upstream_peer_pack_sha256"] ==
           reference["prior_provider_expected"]["upstream_peer_pack_sha256"],
           "original captured source identity")
    ensure(actual["provider_process"] != actual["producer_process"],
           "distinct native provider and producer")
    expected = reference["prior_provider_expected"]
    for key in ("proof_generation", "state_generation", "state_root", "depth_pin"):
        ensure(actual[key] == expected[key], "provider proof identity: " + key)
    for phase in ("provider_files_before", "provider_files_after"):
        ensure(actual[phase] == {"proof": expected["proof_files"],
                                 "state": expected["state_files"]},
               "exact retained provider state: " + phase)

    # The observation collector supplies actual provider accept IDs and
    # records actual ordered READY/terminal markers as emitted. Cases use
    # controller labels only to locate the independently observed connections;
    # those labels may never choose or alter provider protocol/response.
    want = reference["cases"]
    got = actual["cases"]
    ensure(len(got) == len(want) == 13, "socket case count")
    by_id = {x["id"]: x for x in got}
    ensure(len(by_id) == 13 and set(by_id) == {x["id"] for x in want},
           "case roster")
    ids = [x["connection"] for x in got]
    ensure(all(type(n) is int and n >= 0 for n in ids) and len(set(ids)) == 13,
           "distinct actual provider accepts")
    native_positive_processes = set()
    good_conn, bad_conn = {}, {}
    totals = [0, 0, 0]
    archive = reference["positive_expected"]
    known_events = events(archive["events"], expected_count=146)
    requests = [e for e in known_events if e["direction"] == "send"]
    responses = [e for e in known_events if e["direction"] == "recv"]
    def provider_side(rows, direction):
        # Server's own observations use the inverse of the client's direction.
        ensure(all(e["direction"] == direction for e in rows), "provider observation direction")
        return [{**e, "direction": "send" if direction == "recv" else "recv"}
                for e in rows]
    for w in want:
        g = by_id[w["id"]]
        ensure(g["provider_process"] == actual["provider_process"], "one provider")
        ensure(g["network_isolation_verified"] is True and g["actual_provider_accept"] is True,
               "actual bounded socket evidence")
        ensure(g["expected_outcome"] == w["expect"], "case outcome labels")
        ensure(g["requested_version"] == w["version"]
               and g["requested_reader_byte"] == w["lane"], "requested identity")
        ensure(g["state_after_terminal"] ==
               {"proof": expected["proof_files"], "state": expected["state_files"]},
               "retained state unchanged at terminal")
        ensure(g["archive_request_frames"] == w["request_frames"]
               and g["archive_response_frames"] == w["response_frames"],
               "exact archival counts")
        ensure(g["current_admission"] is False
               and g["archive_state_applied"] is False, "no state promotion")
        if w["expect"] == "FULL":
            ensure(g["matched_pong"] is True and g["candidate_only"] is True
                   and g["negotiated_version"] == w["version"]
                   and g["verified_reader_byte"] == w["lane"], "native identity")
            pid = g["requester_process"]
            ensure(pid not in native_positive_processes
                   and pid not in (actual["provider_process"], actual["producer_process"]),
                   "separate actual native requester")
            native_positive_processes.add(pid)
            ensure(g["local_prefix_source_sha256"] == archive["local_prefix_source_sha256"],
                   "independent local prefix")
            ensure(g["acquisition"] == archive["acquisition"], "exact candidate report")
            ensure(g["locator"] == archive["locator"], "locator false authority")
            ensure(events(g["requester_events"], expected_count=146) == known_events,
                   "ordered exact requester frame digests")
            server_req = events(g["provider_requests"], expected_count=26)
            server_res = events(g["provider_responses"], expected_count=120)
            ensure(provider_side(server_req, "recv") == requests, "provider request match")
            ensure(provider_side(server_res, "send") == responses, "provider response match")
            ensure(g["official_protoc_checked"] is True, "original schema independent checks")
            good_conn[g["connection"]] = w
        else:
            ensure(g["actual_handshake_refused"] is True
                   and g["candidate_only"] is False
                   and g["mutation_observed"] == w["mutation"],
                   "real handshake refusal, not local preflight")
            ensure(g["requester_events"] == g["provider_requests"] ==
                   g["provider_responses"] == [], "zero archival traffic")
            bad_conn[g["connection"]] = w
        totals[0] += g["archive_request_frames"] + g["archive_response_frames"]
        totals[1] += g["archive_request_frames"]
        totals[2] += g["archive_response_frames"]
    ensure(totals == [876, 156, 720] and len(good_conn) == 6 and len(bad_conn) == 7,
           "aggregate actual archival observations")

    # READY, CLOSED and REFUSED must be emitted at time of the actual
    # state transition, not grouped/synthesized from final aggregate stats.
    timeline = actual["provider_marker_order"]
    pos = {}
    for i, marker in enumerate(timeline):
        k, kind = marker["connection"], marker["kind"]
        ensure(k in ids and kind in ("READY", "CLOSED", "REFUSED"), "marker identity")
        ensure((k, kind) not in pos, "duplicate marker")
        pos[k, kind] = i
        if kind == "READY":
            ensure(k in good_conn
                   and marker["reader"] == good_conn[k]["lane"]
                   and marker["protocol"] == good_conn[k]["version"],
                   "actual marker identity")
    for k in good_conn:
        ensure((k, "READY") in pos and (k, "CLOSED") in pos
               and (k, "REFUSED") not in pos and pos[k, "READY"] < pos[k, "CLOSED"],
               "positive handshake/terminal order")
    for k in bad_conn:
        ensure((k, "REFUSED") in pos and (k, "CLOSED") in pos
               and (k, "READY") not in pos and pos[k, "REFUSED"] < pos[k, "CLOSED"],
               "negative handshake never ready")

    seq = want[:-2]
    for a, b in zip(seq, want[1:-2]):
        # Prior terminal followed by next actual negotiation or actual refusal.
        x, y = by_id[a["id"]]["connection"], by_id[b["id"]]["connection"]
        ensure(pos[x, "CLOSED"] < pos[y, "READY" if b["expect"] == "FULL" else "REFUSED"],
               "serial reverse/refusal/reconnect sequence")
    a, b = [by_id[w["id"]]["connection"] for w in want[-2:]]
    ensure(pos[by_id[seq[-1]["id"]]["connection"], "CLOSED"] <
           min(pos[a, "READY"], pos[b, "READY"]), "start concurrent pair after reconnects")
    ensure(max(pos[a, "READY"], pos[b, "READY"]) <
           min(pos[a, "CLOSED"], pos[b, "CLOSED"]), "genuine simultaneous READY overlap")
    return {"scope": "digest comparison only; not proof of authenticity",
            "archive_only": True, "cases": 13, "positive": 6, "negative": 7,
            "archive_frames": 876, "unchanged_files": 43,
            "two_native_clients_overlap_required": True}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", required=True, type=Path)
    parser.add_argument("--aggregate-receipt", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(json.loads(args.reference.read_text()),
                             json.loads(args.aggregate_receipt.read_text())),
                     indent=2))
if __name__ == "__main__":
    main()
