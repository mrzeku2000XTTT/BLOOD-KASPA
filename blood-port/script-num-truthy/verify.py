"""Independent oracle for StackEntry::is_truthy script-number bytes.

Python checks the same rule as script_num_truthy. Empty is false.
The last byte with its high bit cleared, or any earlier nonzero byte,
is true. There is no 8-byte limit. Negative zero is false. No network.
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
    "bk-scriptnumtruthy-vcenv.json",
    "bk-scriptnumtruthy-vcenv-dump.py",
    "bk-scriptnumtruthy-vcenv.cmd",
)


def hx(text):
    if text == "":
        return []
    return list(bytes.fromhex(text))


# Official pins plus rows that separate truthiness from an 8-byte integer.
CASES = [
    (hx(""), False),
    (hx("000000"), False),
    (hx("0080"), False),
    (hx("8000"), True),
    (hx("01"), True),
    (hx("80"), False),
    (hx("00"), False),
    (hx("81"), True),
    ([0] * 9, False),
    ([1] + [0] * 8, True),
    (hx("ff"), True),
    (hx("7f"), True),
    (hx("0000"), False),
    (hx("000080"), False),
    (hx("0100"), True),
    (hx("8080"), True),
    (hx("0081"), True),
    (hx("ff00"), True),
    ([0] * 8, False),
    ([0] * 8 + [0x80], False),
    ([1] + [0] * 7 + [0x80], True),
    ([0] * 8 + [1], True),
    ([0x80] + [0] * 8, True),
    ([0] * 16, False),
    ([0] * 15 + [0x80], False),
    ([2] + [0] * 15, True),
]


def script_num_truthy(data):
    if len(data) == 0:
        return False
    if (data[-1] & 127) != 0:
        return True
    for byte in data[:-1]:
        if byte != 0:
            return True
    return False


def prove():
    passed = 0
    for data, expect in CASES:
        got = script_num_truthy(data)
        if got != expect:
            raise SystemExit("truthiness diverged for %s: %s" % (data, got))
        passed += 1
    pins = {
        "": False,
        "000000": False,
        "0080": False,
        "8000": True,
        "01": True,
        "80": False,
        "00": False,
        "81": True,
    }
    for text, expect in pins.items():
        if script_num_truthy(hx(text)) != expect:
            raise SystemExit("pin diverged for %s" % text)
    if script_num_truthy([0] * 9):
        raise SystemExit("nine zero bytes was true")
    if not script_num_truthy([1] + [0] * 8):
        raise SystemExit("01 followed by eight zero bytes was false")
    if script_num_truthy([0] * 8 + [0x80]):
        raise SystemExit("nine-byte negative zero was true")
    source = (HERE / "truthy.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn script_num_truthy(bytes: [u8]) -> bool",
        "if bytes.len() == 0",
        "return false",
        "(bytes[i] & 127) != 0",
        "return true",
        "while i > 0",
        "if bytes[i] != 0",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("truthy.blood missing %s" % token)
    if source.count("return false") != 2:
        raise SystemExit("truthy.blood false paths changed")
    if source.count("return true") != 2:
        raise SystemExit("truthy.blood true paths changed")
    if source.count("//") != 1:
        raise SystemExit("truthy.blood comment count is not 1")
    if "bytes.len() > 8" in source or "bytes.len() > 8" in tests:
        raise SystemExit("package imposes an 8-byte limit")
    for banned in (
        "script_num_decode",
        "script_num_minimal",
        "small_int_opcode",
        "let mut",
        "deserialize_i64",
    ):
        if banned in source or banned in tests:
            raise SystemExit("package contains %s" % banned)
    for token in (
        "script_num_truthy([])",
        "script_num_truthy([0x00, 0x00, 0x00])",
        "script_num_truthy([0x00, 0x80])",
        "script_num_truthy([0x80, 0x00])",
        "script_num_truthy([0x01])",
        "script_num_truthy([0x80])",
        "script_num_truthy([0x00])",
        "script_num_truthy([0x81])",
        "0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00",
        "0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00",
        "0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x80",
        "0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x80",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    if "not a script engine" not in readme or "not a signer" not in readme:
        raise SystemExit("readme missing the scope limit")
    if "no 8-byte limit" not in readme and "There is no 8-byte limit" not in readme:
        raise SystemExit("readme missing the width note")
    if "current_adoption_allowed" not in readme or "live_sync_enabled" not in readme:
        raise SystemExit("readme missing the closed gates")
    if "nine `00`" not in readme:
        raise SystemExit("readme missing the nine-zero pin")
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent script-num truthiness")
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
