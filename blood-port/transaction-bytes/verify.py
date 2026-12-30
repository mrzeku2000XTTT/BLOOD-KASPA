"""Independent oracle for the transaction Borsh outer frame.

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
    "bk-txbytes-vcenv.json",
    "bk-txbytes-vcenv-dump.py",
    "bk-txbytes-vcenv.cmd",
)


def le(value, width):
    return int(value).to_bytes(width, "little")


def encode(version, inputs, input_count, outputs, output_count, tail):
    if input_count > 4294967295 or output_count > 4294967295:
        return None
    return b"".join(
        (
            le(version, 2),
            le(input_count, 4),
            bytes(inputs),
            le(output_count, 4),
            bytes(outputs),
            bytes(tail),
        )
    )


def version_of(encoded):
    if len(encoded) < 6:
        return None
    return int.from_bytes(encoded[0:2], "little")


def input_count_of(encoded):
    if len(encoded) < 6:
        return None
    return int.from_bytes(encoded[2:6], "little")


def prove():
    passed = 0
    if le(1, 2) != b"\x01\x00":
        raise SystemExit("version pins diverged")
    if le(256, 4) != b"\x00\x01\x00\x00":
        raise SystemExit("input count 256 pins diverged")
    if le(1, 4) != b"\x01\x00\x00\x00":
        raise SystemExit("input count 1 pins diverged")
    if (4294967295).to_bytes(4, "little") != b"\xff\xff\xff\xff":
        raise SystemExit("u32 max pins diverged")
    passed += 1
    empty = encode(0, b"", 0, b"", 0, bytes(80))
    if empty != bytes(90):
        raise SystemExit("empty frame is not 90 zero bytes")
    if version_of(empty) != 0 or input_count_of(empty) != 0:
        raise SystemExit("empty frame readers diverged")
    passed += 1
    versioned = encode(1, b"", 0, b"", 0, bytes(80))
    if versioned is None or versioned[0:2] != b"\x01\x00" or len(versioned) != 90:
        raise SystemExit("version 1 pins diverged")
    if version_of(versioned) != 1 or input_count_of(versioned) != 0:
        raise SystemExit("version 1 readers diverged")
    passed += 1
    counted = encode(0, b"", 256, b"", 0, bytes(80))
    if counted is None or counted[2:6] != b"\x00\x01\x00\x00":
        raise SystemExit("input count 256 offset diverged")
    if version_of(counted) != 0 or input_count_of(counted) != 256:
        raise SystemExit("input count 256 readers diverged")
    passed += 1
    inputs = bytes([0x11]) * 50
    body = encode(0, inputs, 1, b"", 0, bytes(80))
    if body is None or len(body) != 140 or body[2:6] != b"\x01\x00\x00\x00":
        raise SystemExit("fifty byte input pins diverged")
    if body[6:56] != inputs or body[56:60] != le(0, 4) or body[60:140] != bytes(80):
        raise SystemExit("fifty byte input layout diverged")
    if version_of(body) != 0 or input_count_of(body) != 1:
        raise SystemExit("fifty byte input readers diverged")
    passed += 1
    marked = encode(1, b"", 0, bytes([0xAB]), 1, bytes([0xCD]))
    if marked is None or len(marked) != 12:
        raise SystemExit("output and tail length diverged")
    if marked[0:2] != b"\x01\x00" or marked[6:10] != le(1, 4) or marked[10] != 0xAB or marked[11] != 0xCD:
        raise SystemExit("output and tail pins diverged")
    passed += 1
    wide = encode(0, b"", 4294967295, b"", 4294967295, b"")
    if wide is None or len(wide) != 10 or wide[2:6] != b"\xff\xff\xff\xff" or wide[6:10] != b"\xff\xff\xff\xff":
        raise SystemExit("u32 max counts diverged")
    if input_count_of(wide) != 4294967295:
        raise SystemExit("u32 max reader diverged")
    passed += 1
    if encode(0, b"", 4294967296, b"", 0, b"") is not None:
        raise SystemExit("input count above u32 was accepted")
    passed += 1
    if encode(0, b"", 0, b"", 4294967296, b"") is not None:
        raise SystemExit("output count above u32 was accepted")
    passed += 1
    for bad in (b"", bytes(5)):
        if version_of(bad) is not None or input_count_of(bad) is not None:
            raise SystemExit("encoded length %s was accepted" % len(bad))
        passed += 1
    six = b"\x01\x00\x00\x01\x00\x00"
    if version_of(six) != 1 or input_count_of(six) != 256:
        raise SystemExit("six byte readers diverged")
    passed += 1
    source = (HERE / "transaction_bytes.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn transaction_bytes(version: u16, inputs: [u8], input_count: u64, outputs: [u8], output_count: u64, tail: [u8]) -> Option<Vec<u8>>",
        "pub fn transaction_version(encoded: [u8]) -> Option<u16>",
        "pub fn transaction_input_count(encoded: [u8]) -> Option<u32>",
        "if input_count > 4294967295",
        "if output_count > 4294967295",
        "if encoded.len() < 6",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("transaction_bytes.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("transaction_bytes.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    if "sign" in source:
        raise SystemExit("transaction_bytes.blood contains sign")
    for banned in ("blake2b", "blake3", "std.hash", "std.crypto"):
        if banned in source:
            raise SystemExit("transaction_bytes.blood contains %s" % banned)
    for token in (
        "encoded.len() == 90",
        "versioned[0] == 1",
        "versioned[1] == 0",
        "counted[2] == 0",
        "counted[3] == 1",
        "counted[4] == 0",
        "counted[5] == 0",
        "encoded.len() == 140",
        "encoded[2] == 1",
        "encoded[3] == 0",
        "encoded[4] == 0",
        "encoded[5] == 0",
        "Vec.filled(50, 0x11u8)",
        "Vec.filled(80, 0u8)",
        "transaction_bytes(0, empty, 4294967296, empty, 0, empty) == .None",
        "transaction_bytes(0, empty, 0, empty, 4294967296, empty) == .None",
        "transaction_version(empty) == .None",
        "transaction_version(short) == .None",
        "transaction_input_count(six) == .Some(256)",
        "transaction_input_count(wide) == .Some(4294967295)",
        "encoded[10] == 0xab",
        "encoded[11] == 0xcd",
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
    for pin in ("90 zero bytes", "01 00", "00 01 00 00", "140", "01 00 00 00", "4294967295"):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent transaction bytes")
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
