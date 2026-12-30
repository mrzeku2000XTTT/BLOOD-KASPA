"""Independent oracle for ComputeCommit Borsh bytes.

Python checks the pinned suffixes with int.to_bytes. No network and no input
frame.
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
    "bk-txcommitbytes-vcenv.json",
    "bk-txcommitbytes-vcenv-dump.py",
    "bk-txcommitbytes-vcenv.cmd",
)


def commit_bytes(version, value):
    if version >= 1:
        if value > 65535:
            return None
        return bytes([1]) + value.to_bytes(2, "little")
    if value > 255:
        return None
    return bytes([0]) + value.to_bytes(1, "little")


def commit_value(version, encoded):
    if version >= 1:
        if len(encoded) != 3 or encoded[0] != 1:
            return None
        return int.from_bytes(encoded[1:3], "little")
    if len(encoded) != 2 or encoded[0] != 0:
        return None
    return encoded[1]


def prove():
    passed = 0
    pins = (
        (0, 256, None),
        (0, 0, bytes([0]) + (0).to_bytes(1, "little")),
        (0, 7, bytes([0]) + (7).to_bytes(1, "little")),
        (0, 255, bytes([0]) + (255).to_bytes(1, "little")),
        (1, 65536, None),
        (1, 0, bytes([1]) + (0).to_bytes(2, "little")),
        (1, 256, bytes([1]) + (256).to_bytes(2, "little")),
        (1, 65535, bytes([1]) + (65535).to_bytes(2, "little")),
        (65535, 1, bytes([1]) + (1).to_bytes(2, "little")),
        (2, 1, bytes([1]) + (1).to_bytes(2, "little")),
    )
    expect_hex = {
        (0, 0): "0000",
        (0, 7): "0007",
        (0, 255): "00ff",
        (1, 0): "010000",
        (1, 256): "010001",
        (1, 65535): "01ffff",
        (65535, 1): "010100",
        (2, 1): "010100",
    }
    for version, value, expected in pins:
        got = commit_bytes(version, value)
        if got != expected:
            raise SystemExit("version %s value %s bytes diverged" % (version, value))
        if expected is None:
            passed += 1
            continue
        if got.hex() != expect_hex[(version, value)]:
            raise SystemExit("version %s value %s hex diverged" % (version, value))
        if commit_value(version, got) != value:
            raise SystemExit("version %s value %s did not round-trip" % (version, value))
        if version == 0 and got[1] != value:
            raise SystemExit("version 0 did not return the second byte")
        passed += 1
    rejects = (
        (0, b""),
        (1, b""),
        (0, b"\x00"),
        (1, b"\x00"),
        (0, b"\x01\x07"),
        (1, b"\x00\x00\x00"),
        (0, b"\x00\x07\x00"),
        (1, b"\x01\x00"),
        (1, b"\x01\x00\x01\x00"),
        (65535, b"\x00\x01"),
    )
    for version, encoded in rejects:
        if commit_value(version, encoded) is not None:
            raise SystemExit("version %s rejected body was accepted" % version)
        passed += 1
    if commit_bytes(0, 0) != (0).to_bytes(1, "little") + (0).to_bytes(1, "little"):
        raise SystemExit("version 0 zero is not two to_bytes units")
    if commit_bytes(1, 256) != bytes([1]) + (256).to_bytes(2, "little"):
        raise SystemExit("version 1 value 256 is not tag plus to_bytes")
    passed += 2
    source = (HERE / "transaction_commit_bytes.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn transaction_commit_bytes(version: u16, value: u64) -> Option<Vec<u8>>",
        "pub fn transaction_commit_value(version: u16, encoded: [u8]) -> Option<u64>",
        "if version >= 1",
        "if value > 255",
        "if value > 65535",
        "out.push(0u8)",
        "out.push(1u8)",
        "push_le(mut out, value, 2)",
        "encoded.len() != 2",
        "encoded.len() != 3",
        "encoded[0] != 0",
        "encoded[0] != 1",
        "return .Some(encoded[1].to_u64())",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("transaction_commit_bytes.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("transaction_commit_bytes.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    if "sign" in source:
        raise SystemExit("transaction_commit_bytes.blood contains sign")
    for banned in ("blake2b", "blake3", "std.hash", "std.crypto"):
        if banned in source:
            raise SystemExit("transaction_commit_bytes.blood contains %s" % banned)
    for token in (
        "transaction_commit_bytes(0, 256) == .None",
        "transaction_commit_bytes(0, 0)",
        "zero[0] == 0",
        "zero[1] == 0",
        "transaction_commit_bytes(0, 7)",
        "seven[1] == 7",
        "transaction_commit_bytes(1, 65536) == .None",
        "transaction_commit_bytes(1, 0)",
        "transaction_commit_bytes(1, 256)",
        "wide[1] == 0",
        "wide[2] == 1",
        "transaction_commit_bytes(1, 65535)",
        "top[1] == 0xff",
        "top[2] == 0xff",
        "transaction_commit_bytes(65535, 1)",
        "encoded[0] == 1",
        "encoded[1] == 1",
        "encoded[2] == 0",
        "transaction_commit_value(0, one) == .None",
        "transaction_commit_value(1, one) == .None",
        "transaction_commit_value(0, count_tag) == .None",
        "transaction_commit_value(1, budget_tag) == .None",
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
    for pin in (
        "00 00",
        "00 07",
        "01 00 00",
        "01 00 01",
        "01 ff ff",
        "01 01 00",
        "256",
        "65536",
        "65535",
    ):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    if "does not encode an input" not in readme or "commit suffix" not in readme:
        raise SystemExit("readme missing the encoding limit")
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent transaction commit bytes")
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
