"""Independent GetBlock full-header reference and staged Blood runner.

The protobuf layout is the pinned RpcBlockHeader / GetBlockResponse field
number order. Hashing here is the standard library BLAKE2b, not the Blood
package. This file does not contact a network.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PORT = HERE.parent
REPO = PORT.parent
HEADER = PORT / "header-parser"
ADAPTER = PORT / "tn10-rpc-header-adapter"
GRPC = PORT / "peer-grpc-transport" / "pkg"
COMMIT = "c0634924948e38f2552450d5f92eb64ac3408e6a"
CONTROL_ID = "395c91a24e3c8257fc0486093d3e79df60ccb7d52d61857723fc24791b140687"
CORPUS_ID = "8fd74661768b785833da64364a6091a2415d3c925c97a544f0c88ee9e0a33860"
POINT_ID = "640d362f902a8e47d751f41114261adf63347495ca829e9324a64de54d7177a5"
PARENT_ID = "1d2aa58b52950f8e2acdeff85bb70abf9deadd8781d67d53bf9cb4b8408ccbe3"
POINT_LOCK = "c40a62c0421c0824c37df28727144316a15b563adf5b716ce6828c56f7e55de5"
PARENT_LOCK = "e6e444b9e79842a9448b0004c42749503bf2f1e91fdd8a86ef52edf6a6793f99"
DROPPED_LOCK = "64ab13e939df05e824b2531afc464791962ca11bb813294689b0b2c214125dcb"
MISSING = "block not in archival header set"
TX_ERROR = "archival header only; transactions are not served"
VCVARS = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
CLANG = r"C:\Program Files\LLVM\bin\clang.exe"


def q(n):
    return int(n).to_bytes(8, "little")


def work_bytes(text):
    if len(text) % 2 == 1:
        text = "0" + text
    return bytes.fromhex(text).lstrip(b"\x00")


def preimage_of(header):
    levels = header["parents"]
    raw = int(header["version"]).to_bytes(2, "little") + q(len(levels))
    for level in levels:
        hashes = level["parentHashes"]
        raw += q(len(hashes)) + b"".join(bytes.fromhex(item) for item in hashes)
    for key in ("hashMerkleRoot", "acceptedIdMerkleRoot", "utxoCommitment"):
        raw += bytes.fromhex(header[key])
    raw += q(header["timestamp"]) + int(header["bits"]).to_bytes(4, "little")
    raw += q(header["nonce"]) + q(header["daaScore"]) + q(header["blueScore"])
    work = work_bytes(header["blueWork"])
    raw += q(len(work)) + work + bytes.fromhex(header["pruningPoint"])
    return raw


def digest_of(header):
    return hashlib.blake2b(preimage_of(header), key=b"BlockHash", digest_size=32).hexdigest()


def varint(value):
    out = bytearray()
    number = int(value)
    while True:
        piece = number & 0x7F
        number >>= 7
        if number:
            out.append(piece | 0x80)
        else:
            out.append(piece)
            return bytes(out)


def tag(field, wire):
    return varint((field << 3) | wire)


def delimited(field, payload):
    return tag(field, 2) + varint(len(payload)) + payload


def proto_string(field, text):
    return delimited(field, text.encode("ascii"))


def to_rpc_hex(text):
    raw = work_bytes(text)
    if not raw:
        return "0"
    return raw.hex().lstrip("0")


def encode_header(header, claimed):
    work = to_rpc_hex(header["blueWork"])
    parts = [
        tag(1, 0) + varint(header["version"]),
        proto_string(3, header["hashMerkleRoot"]),
        proto_string(4, header["acceptedIdMerkleRoot"]),
        proto_string(5, header["utxoCommitment"]),
        tag(6, 0) + varint(header["timestamp"]),
        tag(7, 0) + varint(header["bits"]),
        tag(8, 0) + varint(header["nonce"]),
        tag(9, 0) + varint(header["daaScore"]),
        proto_string(10, work),
    ]
    for level in header["parents"]:
        body = b"".join(proto_string(1, item) for item in level["parentHashes"])
        parts.append(delimited(12, body))
    parts.append(tag(13, 0) + varint(header["blueScore"]))
    parts.append(proto_string(14, header["pruningPoint"]))
    parts.append(proto_string(15, claimed))
    return b"".join(parts)


def read_varint(buf, index):
    value = 0
    shift = 0
    while shift <= 63:
        byte = buf[index]
        index += 1
        value |= (byte & 0x7F) << shift
        if byte < 128:
            return value, index
        shift += 7
    raise ValueError("varint")


def decode_level(buf):
    index = 0
    hashes = []
    while index < len(buf):
        key, index = read_varint(buf, index)
        field, wire = key >> 3, key & 7
        if field != 1 or wire != 2:
            raise ValueError("level shape")
        length, index = read_varint(buf, index)
        hashes.append(buf[index:index + length].decode("ascii"))
        index += length
    return hashes


def decode_header(buf):
    index = 0
    numbers = {}
    strings = {}
    parents = []
    while index < len(buf):
        key, index = read_varint(buf, index)
        field, wire = key >> 3, key & 7
        if wire == 0:
            value, index = read_varint(buf, index)
            numbers[field] = value
        elif wire == 2:
            length, index = read_varint(buf, index)
            chunk = buf[index:index + length]
            index += length
            if field == 12:
                parents.append(decode_level(chunk))
            else:
                strings[field] = chunk.decode("ascii")
        else:
            raise ValueError("wire")
    return numbers, strings, parents


def request_bytes(number, identity, transactions):
    payload = proto_string(1, identity)
    if transactions:
        payload += tag(3, 0) + varint(1)
    return tag(101, 0) + varint(number) + delimited(1025, payload)


def ok_response(number, header):
    block = delimited(1, header)
    body = delimited(3, block)
    return tag(101, 0) + varint(number) + delimited(1026, body)


def err_response(number, message):
    err = proto_string(1, message)
    body = delimited(1000, err)
    return tag(101, 0) + varint(number) + delimited(1026, body)


def load_record(name):
    return json.loads((ADAPTER / "fixtures" / name).read_bytes())


def hex64(value):
    if len(value) != 64 or value != value.lower():
        raise SystemExit("hash text is not lowercase 64 hex: %s" % value[:16])
    int(value, 16)


def check_header(header):
    for key in ("hashMerkleRoot", "acceptedIdMerkleRoot", "utxoCommitment", "pruningPoint"):
        hex64(header[key])
    for level in header["parents"]:
        for item in level["parentHashes"]:
            hex64(item)
    for key in ("version", "timestamp", "bits", "nonce", "daaScore", "blueScore"):
        if int(header[key]) == 0:
            raise SystemExit("zero consensus scalar would be omitted: " + key)


def fn_line(name, text):
    return 'fn %s()->str{"%s"}' % (name, text)


def records_text():
    control = load_record("control.json")
    corpus = load_record("corpus.json")
    point = load_record("point.json")
    parent = load_record("parent.json")
    for record, ident in (
        (control, CONTROL_ID),
        (corpus, CORPUS_ID),
        (point, POINT_ID),
        (parent, PARENT_ID),
    ):
        if record["hash"] != ident:
            raise SystemExit("fixture id changed")
        check_header(record["header"])
    dropped = json.loads(json.dumps(control["header"]))
    dropped["parents"] = dropped["parents"][:-1]
    if digest_of(control["header"]) != CONTROL_ID:
        raise SystemExit("control digest")
    if digest_of(corpus["header"]) != CORPUS_ID:
        raise SystemExit("corpus digest")
    if digest_of(point["header"]) != POINT_LOCK:
        raise SystemExit("point lock %s" % digest_of(point["header"]))
    if digest_of(parent["header"]) != PARENT_LOCK:
        raise SystemExit("parent lock %s" % digest_of(parent["header"]))
    if digest_of(dropped) != DROPPED_LOCK:
        raise SystemExit("dropped lock %s" % digest_of(dropped))
    control_header = encode_header(control["header"], CONTROL_ID)
    corpus_header = encode_header(corpus["header"], CORPUS_ID)
    numbers, strings, parents = decode_header(control_header)
    if len(parents) != 61 or numbers[1] != 2 or strings[15] != CONTROL_ID or len(parents[0]) != 2:
        raise SystemExit("control protobuf shape")
    numbers, strings, parents = decode_header(corpus_header)
    if len(parents) != 61 or strings[15] != CORPUS_ID or len(parents[0]) != 3:
        raise SystemExit("corpus protobuf shape")
    if not (4096 < len(ok_response(1, control_header)) <= 16384):
        raise SystemExit("control response size %s" % len(ok_response(1, control_header)))
    if not (4096 < len(ok_response(2, corpus_header)) <= 16384):
        raise SystemExit("corpus response size %s" % len(ok_response(2, corpus_header)))
    zero = "00" * 32
    rows = [
        ("control_id_hex", CONTROL_ID),
        ("control_preimage_hex", preimage_of(control["header"]).hex()),
        ("control_header_hex", control_header.hex()),
        ("control_request_hex", request_bytes(1, CONTROL_ID, False).hex()),
        ("control_response_hex", ok_response(1, control_header).hex()),
        ("corpus_id_hex", CORPUS_ID),
        ("corpus_preimage_hex", preimage_of(corpus["header"]).hex()),
        ("corpus_header_hex", corpus_header.hex()),
        ("corpus_request_hex", request_bytes(2, CORPUS_ID, False).hex()),
        ("corpus_response_hex", ok_response(2, corpus_header).hex()),
        ("missing_request_hex", request_bytes(3, zero, False).hex()),
        ("missing_response_hex", err_response(3, MISSING).hex()),
        ("point_preimage_hex", preimage_of(point["header"]).hex()),
        ("point_declared_hex", POINT_ID),
        ("point_request_hex", request_bytes(4, POINT_ID, False).hex()),
        ("point_response_hex", err_response(4, MISSING).hex()),
        ("parent_preimage_hex", preimage_of(parent["header"]).hex()),
        ("parent_declared_hex", PARENT_ID),
        ("parent_request_hex", request_bytes(5, PARENT_ID, False).hex()),
        ("parent_response_hex", err_response(5, MISSING).hex()),
        ("dropped_preimage_hex", preimage_of(dropped).hex()),
        ("dropped_true_hex", DROPPED_LOCK),
        ("dropped_request_hex", request_bytes(6, DROPPED_LOCK, False).hex()),
        ("dropped_response_hex", err_response(6, MISSING).hex()),
        ("tx_request_hex", request_bytes(7, CONTROL_ID, True).hex()),
        ("tx_response_hex", err_response(7, TX_ERROR).hex()),
        ("point_lock_hex", POINT_LOCK),
        ("point_lock_request_hex", request_bytes(8, POINT_LOCK, False).hex()),
        ("point_lock_response_hex", err_response(8, MISSING).hex()),
        ("parent_lock_hex", PARENT_LOCK),
        ("parent_lock_request_hex", request_bytes(9, PARENT_LOCK, False).hex()),
        ("parent_lock_response_hex", err_response(9, MISSING).hex()),
    ]
    lines = [
        "// Generated by verify.py --emit from the PR7 archival fixtures.",
        "namespace kaspa.getblock_full_header",
        "",
    ]
    lines.extend(fn_line(name, value) for name, value in rows)
    return ("\n".join(lines) + "\n").encode("ascii")


def adapter_exact():
    for path in ADAPTER.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(REPO).as_posix()
        blob = subprocess.check_output(["git", "-C", str(REPO), "show", "%s:%s" % (COMMIT, rel)])
        if blob != path.read_bytes():
            raise SystemExit("adapter bytes differ from %s: %s" % (COMMIT, rel))
    print("PASS adapter byte-identical", COMMIT[:12])


def source_ledger():
    rows = []
    for path in sorted(HERE.rglob("*")):
        if not path.is_file() or path.name == "SOURCE-SHA256.txt" or "__pycache__" in path.parts:
            continue
        rel = path.relative_to(HERE).as_posix()
        rows.append("%s  %s" % (hashlib.sha256(path.read_bytes()).hexdigest(), rel))
    return ("\n".join(rows) + "\n").encode("ascii")


def prove():
    adapter_exact()
    text = records_text()
    current = (HERE / "records.blood").read_bytes()
    if current != text:
        raise SystemExit("records.blood does not match the independent encoder")
    print("PASS independent preimage, protobuf, and response bytes", len(text))
    ledger = HERE / "SOURCE-SHA256.txt"
    if ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS source ledger", len(ledger.read_bytes().splitlines()), "files")


def blood_executable():
    chosen = os.environ.get("BLOOD_EXE", "").strip()
    if chosen:
        return chosen
    found = shutil.which("blood")
    if found:
        return found
    default = r"C:\Users\mrzek\.blood-0.0.22\bin\blood.exe"
    if Path(default).exists():
        return default
    raise SystemExit("blood executable not found; set BLOOD_EXE")


def copy_tree(source, dest):
    shutil.copytree(source, dest, ignore=shutil.ignore_patterns(".blood", "__pycache__"))


def stage_workspace():
    dest = Path(tempfile.mkdtemp(prefix="bk006-"))
    parser = dest / "header-parser"
    parser.mkdir()
    for filename in ("package.blood", "header.blood", "hash.blood", "parse.blood"):
        source = HEADER / filename
        target = parser / filename
        shutil.copyfile(source, target)
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        print("PASS header-parser", filename, digest)
    copy_tree(ADAPTER, dest / "adapter")
    package = dest / "getblock"
    package.mkdir()
    for source in sorted(HERE.glob("*.blood")):
        shutil.copyfile(source, package / source.name)
    copy_tree(GRPC, dest / "pkg")
    members = [
        "header-parser",
        "adapter",
        "getblock",
        "pkg/grpc",
        "pkg/http",
        "pkg/proto",
        "pkg/schedule",
        "pkg/tls",
        "pkg/tls/io",
        "pkg/verify",
    ]
    (dest / "workspace.blood").write_bytes(
        ('Workspace { members: %s, toolchain: "0.0.22" }\n' % json.dumps(members)).encode("ascii")
    )
    return dest


def base_env():
    env = dict(os.environ)
    env["BLOOD_TOOLCHAIN_AUTO"] = "0"
    env["BLOOD_OFFLINE"] = "1"
    env["BLOOD_NO_VERDICT_CACHE"] = "1"
    return env


def native_env():
    out = Path(tempfile.gettempdir()) / "bk006-vcenv.json"
    helper = Path(tempfile.gettempdir()) / "bk006-vcenv-dump.py"
    helper.write_bytes(
        ("import json, os, pathlib\npathlib.Path(%r).write_bytes(json.dumps(dict(os.environ)).encode())\n" % str(out)).encode("ascii")
    )
    script = Path(tempfile.gettempdir()) / "bk006-vcenv.cmd"
    script.write_bytes(
        (
            "@echo off\r\n"
            'call "%s" >nul\r\n'
            'set "BLOOD_CC=%s"\r\n'
            'set "PATH=%s;%%PATH%%"\r\n'
            "set BLOOD_TOOLCHAIN_AUTO=0\r\n"
            "set BLOOD_OFFLINE=1\r\n"
            "set BLOOD_NO_VERDICT_CACHE=1\r\n"
            '"%s" "%s"\r\n'
            % (VCVARS, CLANG, str(Path(CLANG).parent), sys.executable, helper)
        ).encode("ascii")
    )
    subprocess.run(["cmd", "/c", str(script)], check=True)
    env = json.loads(out.read_bytes())
    env["BLOOD_TOOLCHAIN_AUTO"] = "0"
    env["BLOOD_OFFLINE"] = "1"
    env["BLOOD_NO_VERDICT_CACHE"] = "1"
    env["BLOOD_CC"] = CLANG
    return env


def run_blood(dest, args, env):
    exe = blood_executable()
    print("RUN", " ".join(args), flush=True)
    subprocess.run([exe] + args, cwd=dest, env=env, check=True)


def wait_line(lines, lock, prefix, timeout):
    end = time.time() + timeout
    while time.time() < end:
        with lock:
            for line in lines:
                if line.startswith(prefix):
                    return line
        time.sleep(0.05)
    raise SystemExit("timeout waiting for " + prefix)


def socket_roundtrip(exe, env):
    server = subprocess.Popen(
        [str(exe), "server"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
    )
    lines = []
    errors = []
    lock = threading.Lock()

    def pump(pipe, sink):
        try:
            for raw in iter(pipe.readline, b""):
                text = raw.decode("utf-8", "replace")
                with lock:
                    sink.append(text)
        finally:
            pipe.close()

    threading.Thread(target=pump, args=(server.stdout, lines), daemon=True).start()
    threading.Thread(target=pump, args=(server.stderr, errors), daemon=True).start()
    try:
        ready = wait_line(lines, lock, "READY 127.0.0.1 ", 30)
        if "archivalOnly=true" not in ready or "currentAdmission=false" not in ready or "liveSync=false" not in ready:
            raise SystemExit(ready)
        port = ready.split()[2]
        modes = ["valid", "malformed", "unsupported", "wrong-path"]
        for index, mode in enumerate(modes, 1):
            client = subprocess.run(
                [str(exe), "client", port, mode],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                env=env,
                timeout=40,
            )
            out = client.stdout.decode("utf-8", "replace")
            err = client.stderr.decode("utf-8", "replace")
            print(out.strip())
            if err.strip():
                print(err.strip())
            if client.returncode != 0 or ("CLIENT PASS %s" % mode) not in out:
                raise SystemExit("client %s failed rc=%s" % (mode, client.returncode))
            wait_line(lines, lock, "CONNECTION %s CLOSED" % index, 20)
        closed = wait_line(lines, lock, "SERVER CLOSED", 20)
        server.wait(timeout=20)
        if server.returncode != 0:
            raise SystemExit("server rc %s" % server.returncode)
        print("PASS local socket", closed.strip())
    finally:
        if server.poll() is None:
            server.kill()
        with lock:
            err_text = "".join(errors).strip()
        if err_text:
            print(err_text)


def run_engine(engine):
    prove()
    dest = stage_workspace()
    env = native_env() if engine == "native" else base_env()
    try:
        run_blood(dest, ["check", "getblock"], env)
        lint = subprocess.run(
            [blood_executable(), "lint", "getblock"],
            cwd=dest,
            env=env,
            check=False,
            capture_output=True,
        )
        lint_text = lint.stdout.decode("utf-8", "replace") + lint.stderr.decode("utf-8", "replace")
        print(lint_text.strip())
        if lint.returncode != 0 or "0 lint findings" not in lint_text:
            raise SystemExit("lint findings")
        timeout = "600" if engine == "native" else "180"
        run_blood(dest, ["test", "adapter", "--engine", engine, "--timeout", timeout] + (["--release"] if engine == "native" else []), env)
        run_blood(dest, ["test", "getblock", "--engine", engine, "--timeout", timeout] + (["--release"] if engine == "native" else []), env)
        if engine == "native":
            binary = dest / "getblock-full-header.exe"
            run_blood(dest, ["build", "kaspa.getblock_full_header.main", "-o", str(binary)], env)
            socket_roundtrip(binary, env)
        print("PASS blood", engine)
    finally:
        shutil.rmtree(dest, ignore_errors=True)


def main():
    if "--emit" in sys.argv:
        (HERE / "records.blood").write_bytes(records_text())
        print("emitted records.blood")
    if "--engine" in sys.argv:
        engine = sys.argv[sys.argv.index("--engine") + 1]
        if engine not in ("vm", "native"):
            raise SystemExit("engine must be vm or native")
        run_engine(engine)
        return
    prove()
    print("PASS verify")


if __name__ == "__main__":
    main()
