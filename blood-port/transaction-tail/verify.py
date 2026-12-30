"""Independent oracle for the transaction tail after the output vector.

Python checks the pins with int.to_bytes. No network, no hash, and no
transaction builder.
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
VCVARS = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
CLANG = r"C:\Program Files\LLVM\bin\clang.exe"
SCRATCH = (
    "bk-txtail-vcenv.json",
    "bk-txtail-vcenv-dump.py",
    "bk-txtail-vcenv.cmd",
)


def le(value, width):
    return int(value).to_bytes(width, "little")


def encode(lock_time, subnetwork, gas, payload, mass, cached_id):
    if len(subnetwork) != 20 or len(cached_id) != 32 or len(payload) > 4294967295:
        return None
    return b"".join(
        (
            le(lock_time, 8),
            bytes(subnetwork),
            le(gas, 8),
            le(len(payload), 4),
            bytes(payload),
            le(mass, 8),
            bytes(cached_id),
        )
    )


def accepted(encoded):
    if len(encoded) < 40:
        return False
    n = int.from_bytes(encoded[36:40], "little")
    return len(encoded) == 80 + n


def prove():
    passed = 0
    if le(1, 4) != b"\x01\x00\x00\x00":
        raise SystemExit("payload length pins diverged")
    if le(256, 8) != b"\x00\x01\x00\x00\x00\x00\x00\x00":
        raise SystemExit("lock time pins diverged")
    if le(513, 8) != b"\x01\x02\x00\x00\x00\x00\x00\x00":
        raise SystemExit("gas pins diverged")
    if le(1024, 8) != b"\x00\x04\x00\x00\x00\x00\x00\x00":
        raise SystemExit("mass pins diverged")
    passed += 1
    empty = encode(0, bytes(20), 0, b"", 0, bytes(32))
    if empty != bytes(80):
        raise SystemExit("empty tail is not 80 zero bytes")
    passed += 1
    sub = bytes([0x11]) * 20
    payload = bytes([0xAB])
    cached = bytes([0x22]) * 32
    body = encode(256, sub, 513, payload, 1024, cached)
    if body is None or len(body) != 81:
        raise SystemExit("one-byte payload length diverged")
    if body[36:40] != le(1, 4) or body[40] != 0xAB:
        raise SystemExit("one-byte payload pins diverged")
    if body[8:28] != sub:
        raise SystemExit("subnetwork offset diverged")
    if body[0:8] != le(256, 8) or body[28:36] != le(513, 8) or body[41:49] != le(1024, 8):
        raise SystemExit("numeric tail pins diverged")
    if body[49:81] != cached:
        raise SystemExit("cached id offset diverged")
    if not accepted(body):
        raise SystemExit("one-byte payload was rejected")
    passed += 1
    wide_payload = bytes([1, 2, 3])
    wide_id = bytes([7]) * 32
    wide = encode(0, bytes(20), 0, wide_payload, 1, wide_id)
    if wide is None or len(wide) != 83 or wide[36:40] != le(3, 4):
        raise SystemExit("three-byte payload length diverged")
    if wide[40:43] != wide_payload or wide[43:51] != le(1, 8) or wide[51:83] != wide_id:
        raise SystemExit("three-byte payload offsets diverged")
    passed += 1
    for bad_sub in (bytes(19), bytes(21)):
        if encode(0, bad_sub, 0, b"", 0, bytes(32)) is not None:
            raise SystemExit("subnetwork length %s was accepted" % len(bad_sub))
        passed += 1
    for bad_id in (bytes(31), bytes(33)):
        if encode(0, bytes(20), 0, b"", 0, bad_id) is not None:
            raise SystemExit("cached id length %s was accepted" % len(bad_id))
        passed += 1
    for bad in (b"", bytes(79), bytes(81)):
        if accepted(bad):
            raise SystemExit("encoded length %s was accepted" % len(bad))
        passed += 1
    marked = bytearray(80)
    marked[36] = 1
    if accepted(marked):
        raise SystemExit("short payload length was accepted")
    passed += 1
    extra = bytearray(82)
    extra[36] = 1
    extra[40] = 0xAB
    if accepted(extra):
        raise SystemExit("long payload length was accepted")
    passed += 1
    if (4294967295).to_bytes(4, "little") != b"\xff\xff\xff\xff":
        raise SystemExit("u32 max length pins diverged")
    if encode(0, bytes(20), 0, b"", 0, bytes(32)) is None:
        raise SystemExit("empty payload was rejected")
    passed += 1
    source = (HERE / "transaction_tail.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn transaction_tail_bytes(lock_time: u64, subnetwork: [u8], gas: u64, payload: [u8], mass: u64, cached_id: [u8]) -> Option<Vec<u8>>",
        "pub fn transaction_tail_lock_time(encoded: [u8]) -> Option<u64>",
        "pub fn transaction_tail_subnetwork(encoded: [u8]) -> Option<Vec<u8>>",
        "pub fn transaction_tail_gas(encoded: [u8]) -> Option<u64>",
        "pub fn transaction_tail_payload(encoded: [u8]) -> Option<Vec<u8>>",
        "pub fn transaction_tail_mass(encoded: [u8]) -> Option<u64>",
        "pub fn transaction_tail_cached_id(encoded: [u8]) -> Option<Vec<u8>>",
        "if subnetwork.len() != 20",
        "if cached_id.len() != 32",
        "if payload.len() > 4294967295",
        "if encoded.len() != 80 + n",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("transaction_tail.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("transaction_tail.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    if "sign" in source:
        raise SystemExit("transaction_tail.blood contains sign")
    for banned in ("blake2b", "blake3", "std.hash", "std.crypto"):
        if banned in source:
            raise SystemExit("transaction_tail.blood contains %s" % banned)
    for token in (
        "encoded.len() == 80",
        "encoded.len() == 81",
        "encoded[36] == 1",
        "encoded[37] == 0",
        "encoded[38] == 0",
        "encoded[39] == 0",
        "encoded[40] == 0xab",
        "encoded[8] == 0x11",
        "encoded[27] == 0x11",
        "Vec.filled(19, 0x11u8)",
        "Vec.filled(21, 0x11u8)",
        "Vec.filled(31, 0x22u8)",
        "Vec.filled(33, 0x22u8)",
        "transaction_tail_bytes(0, sub19, 0, payload, 0, id32) == .None",
        "transaction_tail_bytes(0, sub21, 0, payload, 0, id32) == .None",
        "transaction_tail_bytes(0, sub20, 0, payload, 0, id31) == .None",
        "transaction_tail_bytes(0, sub20, 0, payload, 0, id33) == .None",
        "transaction_tail_lock_time(empty) == .None",
        "transaction_tail_lock_time(short) == .None",
        "transaction_tail_lock_time(marked) == .None",
        "transaction_tail_lock_time(extra) == .None",
        "transaction_tail_mass(encoded) == .Some(1024)",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    scope = "not a script engine and not a signer"
    if not any(scope in line for line in readme.splitlines()):
        raise SystemExit("readme scope limit is not one line")
    if "current_adoption_allowed" not in readme or "live_sync_enabled" not in readme:
        raise SystemExit("readme missing the closed gates")
    for pin in ("80 zero bytes", "0xab", "01 00 00 00", "0x11", "4294967295"):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent transaction tail")
    print("PASS values", passed)
    print("PASS source ledger", len(ledger.read_bytes().splitlines()), "files")


def source_ledger():
    rows = []
    for path in sorted(HERE.rglob("*")):
        if not path.is_file() or path.name == "SOURCE-SHA256.txt":
            continue
        if "__pycache__" in path.parts or ".blood" in path.parts:
            continue
        if path.suffix == ".pyc":
            continue
        rel = path.relative_to(HERE).as_posix()
        rows.append("%s  %s" % (hashlib.sha256(path.read_bytes()).hexdigest(), rel))
    return ("\n".join(rows) + "\n").encode("ascii")


def blood_executable():
    chosen = os.environ.get("BLOOD_EXE", "").strip()
    if chosen:
        return chosen
    found = shutil.which("blood")
    if found:
        return found
    raise SystemExit("blood executable not found; set BLOOD_EXE")


def base_env():
    env = dict(os.environ)
    env["BLOOD_TOOLCHAIN_AUTO"] = "0"
    env["BLOOD_OFFLINE"] = "1"
    env["BLOOD_NO_VERDICT_CACHE"] = "1"
    env["BLOOD_EXE"] = blood_executable()
    return env


def cleanup_scratch():
    root = Path(tempfile.gettempdir())
    for name in SCRATCH:
        path = root / name
        if path.exists():
            path.unlink()


def native_env():
    out = Path(tempfile.gettempdir()) / SCRATCH[0]
    helper = Path(tempfile.gettempdir()) / SCRATCH[1]
    helper.write_bytes(
        ("import json, os, pathlib\npathlib.Path(%r).write_bytes(json.dumps(dict(os.environ)).encode())\n" % str(out)).encode("ascii")
    )
    script = Path(tempfile.gettempdir()) / SCRATCH[2]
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
    env = __import__("json").loads(out.read_bytes())
    env["BLOOD_TOOLCHAIN_AUTO"] = "0"
    env["BLOOD_OFFLINE"] = "1"
    env["BLOOD_NO_VERDICT_CACHE"] = "1"
    env["BLOOD_CC"] = CLANG
    env["BLOOD_EXE"] = blood_executable()
    return env


def run_blood(args, env):
    print("RUN", " ".join(args), flush=True)
    result = subprocess.run([blood_executable()] + args, cwd=HERE, env=env, check=False)
    if result.returncode != 0:
        raise SystemExit("blood failed %s" % result.returncode)


def run_engine(engine):
    prove()
    env = native_env() if engine == "native" else base_env()
    try:
        run_blood(["check"], env)
        lint = subprocess.run(
            [blood_executable(), "lint"],
            cwd=HERE,
            env=env,
            check=False,
            capture_output=True,
        )
        lint_text = lint.stdout.decode("utf-8", "replace") + lint.stderr.decode("utf-8", "replace")
        print(lint_text.strip())
        if lint.returncode != 0 or "0 lint findings" not in lint_text:
            raise SystemExit("lint findings")
        timeout = "600" if engine == "native" else "180"
        args = ["test", "--engine", engine, "--timeout", timeout]
        if engine == "native":
            args.append("--release")
        run_blood(args, env)
        print("PASS blood", engine)
    finally:
        if engine == "native":
            cleanup_scratch()


def main():
    os.environ["BLOOD_EXE"] = os.environ.get("BLOOD_EXE", r"C:\Users\mrzek\.blood-0.0.22\bin\blood.exe")
    os.environ["BLOOD_TOOLCHAIN_AUTO"] = "0"
    os.environ["BLOOD_OFFLINE"] = "1"
    os.environ["BLOOD_NO_VERDICT_CACHE"] = "1"
    if "--ledger" in sys.argv:
        (HERE / "SOURCE-SHA256.txt").write_bytes(source_ledger())
        print("wrote ledger", len(source_ledger().splitlines()))
    if "--engine" in sys.argv:
        run_engine(sys.argv[sys.argv.index("--engine") + 1])
        return
    if "--ledger" not in sys.argv:
        prove()


if __name__ == "__main__":
    main()
