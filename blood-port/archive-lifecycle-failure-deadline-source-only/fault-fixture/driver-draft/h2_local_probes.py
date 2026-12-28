"""Source-only BK005 fixture helpers for the existing isolated provider harness.

No independent CLI; the caller must already have started the exact own-child
provider and activated the namespace guard. No raw protocol data is emitted
or retained. The setup probe sends zero bytes. The preface conformance probe
uses one ordinary standard-library HTTP/1.1 HEAD request, not crafted frames.
"""
import http.client
import os
import re
import socket
import time

MAX_WAIT_SECONDS = 5.0


def _lines(ctx):
    return ctx["cl"].read_text().splitlines()


def _owns_ready_provider(ctx):
    # The original BK004 harness is PID 1 inside its disposable isolated
    # namespaces. Its check() verifies that isolation throughout the run.
    assert os.getpid() == 1
    ctx["check"]()
    provider = ctx["c"]
    port = ctx["port"]
    assert isinstance(port, int) and 1024 <= port <= 65535
    assert provider.poll() is None
    marker = re.compile(
        rf"ARCHIVE PEER READER READY 127\.0\.0\.1 {port} PID {provider.pid} "
        r"rows=116 root=[0-9a-f]{64} proof=[0-9a-f]{64} "
        r"state=[0-9a-f]{64} depth=[0-9a-f]{64} "
        r"archivalOnly=true currentAdmission=false"
    )
    assert len([line for line in _lines(ctx) if marker.fullmatch(line)]) == 1
    assert ctx["listening"](port)
    return port


def _terminal_prefixes(index):
    return (
        f"ARCHIVE PEER READER CONNECTION {index} CLOSED ",
        f"ARCHIVE PEER READER INTERRUPTED {index} ",
        f"ARCHIVE PEER READER REFUSED {index} ",
    )


def _healthy_held(ctx, healthy, sibling_index):
    _owns_ready_provider(ctx)
    reader, protocol = healthy["reader"], healthy["version"]
    assert reader in (17, 18) and protocol in (10, 11)
    assert healthy["proc"].poll() is None
    provider_lines = _lines(ctx)
    own_ready = f"ARCHIVE PEER SESSION READY {sibling_index} reader={reader} protocol={protocol}"
    assert provider_lines.count(own_ready) == 1
    assert not any(line.startswith(_terminal_prefixes(sibling_index)) for line in provider_lines)
    own_logs = healthy["out"].read_text().splitlines()
    assert own_logs.count(f"BK004 HEALTHY BARRIER reader={reader} waiting=true") == 1
    assert not any(line.startswith(("EVENT ", "BK004 HEALTHY RELEASED ")) for line in own_logs)
    return provider_lines.index(own_ready)


def _await_fault_terminal(ctx, healthy, sibling_index, fault_index, reason, healthy_ready):
    deadline = time.monotonic() + MAX_WAIT_SECONDS
    accept = f"ARCHIVE PEER TRANSPORT ACCEPT {fault_index} active=2"
    terminal = (
        f"ARCHIVE PEER READER INTERRUPTED {fault_index} reason={reason} "
        "pong=false idle=true requests=0 queuedResponses=0"
    )
    while time.monotonic() < deadline:
        _healthy_held(ctx, healthy, sibling_index)
        lines = _lines(ctx)
        if terminal in lines:
            assert lines.count(accept) == lines.count(terminal) == 1
            assert healthy_ready < lines.index(accept) < lines.index(terminal)
            assert not any(
                line.startswith(
                    (
                        f"ARCHIVE PEER SESSION READY {fault_index} ",
                        f"READ REQUEST {fault_index} ",
                        f"READ RESPONSE {fault_index} ",
                        f"ARCHIVE PEER PROTOCOL {fault_index} ",
                        f"ARCHIVE PEER READER CONNECTION {fault_index} CLOSED ",
                        f"ARCHIVE PEER READER REFUSED {fault_index} ",
                    )
                ) for line in lines
            )
            return
        time.sleep(.025)
    raise TimeoutError("BK005 expected isolated fault terminal was absent")


def injected_setup_probe(ctx, healthy, sibling_index=0, fault_index=1):
    """One accepted zero-byte client; actual setup-loop branch, injected typed failure.

    The test-stage provider wrapper consumes/closes this exact accepted fd
    once and returns the typed setup error. It does not manipulate host
    resource limits, global clock, or unrelated descriptors.
    """
    assert (sibling_index, fault_index) == (0, 1)
    port = _owns_ready_provider(ctx)
    healthy_ready = _healthy_held(ctx, healthy, sibling_index)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(MAX_WAIT_SECONDS)
        probe.connect(("127.0.0.1", port))
        # No send, no half-close, no malformed wire. The remote provider owns
        # the close; client timeout is not acceptable as a pass.
        try:
            assert probe.recv(1) == b""
            remote_close = "eof"
        except (ConnectionResetError, ConnectionAbortedError):
            remote_close = "reset_or_abort"
        _await_fault_terminal(ctx, healthy, sibling_index, fault_index, "h2-setup", healthy_ready)
    return dict(
        test="typed_injected_h2_setup_failure",
        provider_index=fault_index,
        healthy_sibling_index=sibling_index,
        real_local_tcp_accept=True,
        typed_setup_failure_injected=True,
        natural_host_resource_failure=False,
        accept_active_two_is_reservation_not_two_constructed_h2_sessions=True,
        observed_peer_close=remote_close,
        client_bytes_sent=0,
        successful_archive_frames=0,
        failure_side_archive_requests=0,
        failure_side_queued_responses=0,
        healthy_held_through_fault=True,
    )


def ordinary_http1_preface_probe(ctx, healthy, sibling_index=3, fault_index=4):
    """Optional distinct request-protocol conformance case; NOT H2 setup failure.

    The normal built-in client sends one HEAD /, then waits for the provider
    to close or refuse the incorrect request protocol. It never publishes
    response bytes or raw wire data and never accepts local timeout as proof.
    """
    assert (sibling_index, fault_index) == (3, 4)
    port = _owns_ready_provider(ctx)
    healthy_ready = _healthy_held(ctx, healthy, sibling_index)
    with_response = False
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=MAX_WAIT_SECONDS)
    try:
        # Standard read-only request, exactly one ordinary HTTP connection.
        # Must return from request before recording a peer terminal outcome.
        conn.request("HEAD", "/")
        try:
            response = conn.getresponse()
        except (
            http.client.RemoteDisconnected,
            http.client.BadStatusLine,
            ConnectionResetError,
            ConnectionAbortedError,
        ):
            # Deliberately don't print exception text: BadStatusLine may contain
            # binary bytes. Only class-level failure + actual provider receipt matters.
            pass
        else:
            with_response = True
            response.close()
        assert not with_response
        # Even the client's HTTP-level parse error alone is insufficient.
        # Demand provider's actual pre-Pong terminal before our explicit close.
        _await_fault_terminal(ctx, healthy, sibling_index, fault_index, "dropped", healthy_ready)
    finally:
        conn.close()
    return dict(
        test="ordinary_http1_to_prior_knowledge_h2_preface",
        provider_index=fault_index,
        healthy_sibling_index=sibling_index,
        real_local_tcp_accept=True,
        typed_setup_failure_injected=False,
        normal_http1_request=True,
        provider_pre_pong_drop=True,
        exact_parser_reason_from_provider=False,
        successful_archive_frames=0,
        failure_side_archive_requests=0,
        failure_side_queued_responses=0,
        healthy_held_through_fault=True,
    )
