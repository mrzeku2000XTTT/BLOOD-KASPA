"""Independent gRPC client. All request and response types come from the official descriptors."""
from bisect import bisect_right
from copy import deepcopy
import json
from queue import Queue
import re
import subprocess
from threading import Thread

import grpc
from google.protobuf import descriptor_pb2, descriptor_pool, json_format, message_factory

MAX = (1 << 64) - 1


class Schema:
    def __init__(self, raw):
        pool = descriptor_pool.DescriptorPool()
        for file in descriptor_pb2.FileDescriptorSet.FromString(raw).file:
            pool.Add(file)
        method = pool.FindMethodByName("protowire.RPC.MessageStream")
        if not (method.client_streaming and method.server_streaming):
            raise ValueError("expected a bidirectional method")
        self.path = "/" + method.containing_service.full_name + "/" + method.name
        self.request = message_factory.GetMessageClass(method.input_type)
        self.response = message_factory.GetMessageClass(method.output_type)


def block_cases(schema, fixtures):
    def read(name):
        return json.loads((fixtures / (name + ".json")).read_bytes())

    cases = []
    for name, number in (("control", 0), ("corpus", MAX)):
        record = read(name)
        request, response = schema.request(id=number), schema.response(id=number)
        request.getBlockRequest.hash = record["hash"]
        header = response.getBlockResponse.block.header
        json_format.ParseDict({**record["header"], "hash": record["hash"]}, header)
        if len(header.parents) != 61:
            raise ValueError("incomplete archival header")
        cases.append((request, response))

    for number, name in enumerate(("point", "parent", "unknown", "control"), 1):
        request, response = schema.request(id=number), schema.response(id=number)
        request.getBlockRequest.hash = "00" * 32 if name == "unknown" else read(name)["hash"]
        request.getBlockRequest.includeTransactions = name == "control"
        response.getBlockResponse.error.message = (
            "archival header only; transactions are not served" if name == "control"
            else "block not in archival header set")
        cases.append((request, response))
    return cases


def timestamp(points, score):
    # Independent per-score lookup, with no sorting of the query.
    index = bisect_right(points, (score, MAX)) - 1
    low, start = points[index]
    if index == len(points) - 1:
        return min(MAX, start + 100 * (score - low))
    high, end = points[index + 1]
    return start + int((end - start) * ((score - low) / (high - low)))


def daa_cases(schema, points):
    cases = []
    anchors = [x for x, _ in points]
    queries = [
        (0, []), (MAX, anchors), (1, anchors[::-1] + anchors),
        (2, [1250000, 0, 1312860, 40000, 40000, 1312910, MAX]),
        (3, [0] * 33), (4, [s + delta for s in anchors[1:] for delta in (-1, 1)]),
    ]
    for number, scores in queries:
        request, response = schema.request(id=number), schema.response(id=number)
        payload = request.getDaaScoreTimestampEstimateRequest
        payload.SetInParent()
        payload.daaScores.extend(scores)
        reply = response.getDaaScoreTimestampEstimateResponse
        reply.SetInParent()
        if len(scores) > 32:
            reply.error.message = "archival DAA sample query exceeds 32 scores"
        else:
            reply.timestamps.extend(timestamp(points, s) for s in scores)
        cases.append((request, response))
    return cases


def exchange(port, schema, label, pairs, expected, wrong_path=False):
    # Read each answer before sending the next request. A half-close must not be
    # required to get a response. None denotes a request with no allowed reply.
    pending = Queue()
    path = schema.path + ("Unknown" if wrong_path else "")
    options = (("grpc.enable_http_proxy", 0), ("grpc.enable_retries", 0),
               ("grpc.use_local_subchannel_pool", 1))
    with grpc.insecure_channel(f"127.0.0.1:{port}", options=options) as channel:
        stream = channel.stream_stream(path)(iter(pending.get, None), timeout=10)
        try:
            for index, (request, response) in enumerate(pairs):
                pending.put(request if isinstance(request, bytes) else request.SerializeToString())
                if response is not None:
                    raw = next(stream)
                    decoded = schema.response.FromString(raw)
                    if decoded != response or raw != response.SerializeToString(deterministic=True):
                        raise AssertionError(f"{label} reply {index} differs from schema bytes, id={response.id}")
            pending.put(None)
            try:
                if next(stream, None) is not None:
                    raise AssertionError(f"{label} emitted an extra reply")
            except grpc.RpcError as exc:
                if exc.code() != expected:
                    raise
            if stream.code() != expected:
                raise AssertionError(f"{label} expected {expected}, received {stream.code()}")
        finally:
            pending.put(None)
            stream.cancel()
    print(f"PASS {label} replies={sum(r is not None for _, r in pairs)} status={expected.name}", flush=True)


def run_server(binary, schema, tests):
    with subprocess.Popen([str(binary), "server"], stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, text=True) as process:
        lines = Queue()

        def read_lines():
            for line in process.stdout:
                lines.put(line.rstrip())
            lines.put("<EOF>")

        Thread(target=read_lines, daemon=True).start()
        try:
            ready = lines.get(timeout=30)
            match = re.fullmatch(r"READY 127\.0\.0\.1 (\d+) PID (\d+) archivalOnly=true currentAdmission=false liveSync=false", ready)
            if not match or int(match[2]) != process.pid or not 1024 <= int(match[1]) <= 65535:
                raise RuntimeError(f"unexpected server readiness: {ready}")
            for i, test in enumerate(tests, 1):
                try:
                    exchange(int(match[1]), schema, *test)
                except Exception as error:
                    error.add_note(f"{binary.parent.name} connection {i}, scenario {test[0]}")
                    raise
                if lines.get(timeout=10) != f"CONNECTION {i} CLOSED":
                    raise RuntimeError(f"connection {i} did not close cleanly")
            if lines.get(timeout=10) != f"SERVER CLOSED PID {process.pid}" or process.wait(timeout=10) != 0:
                raise RuntimeError("server did not exit cleanly")
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()


def verify_service(binary, schema, cases):
    print("Checking", binary.parent.name, flush=True)
    code = grpc.StatusCode
    unsupported = schema.request(id=42)
    unsupported.getInfoRequest.SetInParent()
    run_server(binary, schema, [
        ("schema", cases, code.OK),
        ("malformed", [(bytes([0x80]), None)], code.INVALID_ARGUMENT),
        ("unsupported", [(unsupported, None)], code.UNIMPLEMENTED),
        ("wrong-path", [(cases[0][0], None)], code.UNIMPLEMENTED, True),
    ])
    # Keep the budget probes small so transport flow control is not the limiting factor.
    small = cases[4]
    limit = []
    for number in range(120, 136):  # Exercise the 127/128 varint boundary.
        request, response = deepcopy(small)
        request.id = response.id = number
        limit.append((request, response))
    run_server(binary, schema, [
        ("empty-stream", [], code.INVALID_ARGUMENT),
        ("limit", limit, code.OK),
        ("over-limit", limit + [(small[0], None)], code.RESOURCE_EXHAUSTED),
        ("valid-after-error", [small, cases[1]], code.OK),
    ])
