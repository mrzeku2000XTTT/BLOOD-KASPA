"""Independent oracle for the txscript substring helper.

Python checks substring from crypto/txscript/src/opcodes/mod.rs at
2607c4629fe3eddad4e957247c6955358fc96e04. MAX_SCRIPT_ELEMENT_SIZE is
1000000. Status 1 is an inverted range, status 2 is a span longer than
1000000, and status 3 is out of bounds. Status 0 copies data[start:end].
No script is executed. No network.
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
    "bk-substr-vcenv.json",
    "bk-substr-vcenv-dump.py",
    "bk-substr-vcenv.cmd",
)

CAP = 1000000
PINS = (
    (4, 1, 3, 0, bytes([1, 2, 3, 4]), bytes([2, 3])),
    (4, 0, 0, 0, bytes([1, 2, 3, 4]), b""),
    (4, 0, 4, 0, bytes([1, 2, 3, 4]), bytes([1, 2, 3, 4])),
    (4, 4, 4, 0, bytes([1, 2, 3, 4]), b""),
    (4, 5, 5, 3, bytes([1, 2, 3, 4]), b""),
    (4, 3, 1, 1, bytes([1, 2, 3, 4]), b""),
    (0, 0, 1000001, 2, b"", b""),
    (0, 0, 1000000, 3, b"", b""),
    (1000000, 0, 1000000, 0, None, None),
    (4, 2, 2, 0, bytes([1, 2, 3, 4]), b""),
)


def script_substring_status(data_len, start, end):
    if start > end:
        return 1
    diff = end - start
    if diff > CAP:
        return 2
    if start > data_len or end > data_len:
        return 3
    return 0


def script_substring(data, start, end):
    if script_substring_status(len(data), start, end) != 0:
        return b""
    return bytes(data[start:end])


def prove():
    passed = 0
    if CAP != 1000000:
        raise SystemExit("element cap is not 1000000")
    passed += 1
    blob = b"\x5a" * CAP
    for data_len, start, end, expected, data, copy in PINS:
        if script_substring_status(data_len, start, end) != expected:
            raise SystemExit("status pin diverged for %s %s %s" % (data_len, start, end))
        passed += 1
        if data is None:
            if script_substring(blob, start, end) != blob:
                raise SystemExit("exact cap copy diverged")
            passed += 1
            continue
        if script_substring(data, start, end) != copy:
            raise SystemExit("copy pin diverged for %s %s %s" % (data_len, start, end))
        passed += 1
    if script_substring_status(4, 3, 1) != 1:
        raise SystemExit("inverted interior range was not status 1")
    if script_substring_status(4, 0, CAP + 1) != 2:
        raise SystemExit("overlong span on short data was not status 2")
    if script_substring_status(CAP, 0, CAP) != 0:
        raise SystemExit("diff of 1000000 was rejected")
    if script_substring_status(0, 0, CAP) != 3:
        raise SystemExit("exact cap on empty data was not status 3")
    if script_substring(bytes([1, 2, 3, 4]), 4, 4) != b"":
        raise SystemExit("empty slice at the end was not empty")
    if script_substring(bytes([1, 2, 3, 4]), 5, 5) != b"":
        raise SystemExit("start == end == data_len + 1 copied bytes")
    passed += 6
    if script_substring(blob, 0, CAP + 1) != b"":
        raise SystemExit("diff above 1000000 copied bytes")
    if script_substring(b"", 0, CAP) != b"":
        raise SystemExit("out of bounds exact cap copied bytes")
    passed += 2
    source = (HERE / "substring.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for signature in (
        "pub fn script_substring_status(data_len: u64, start: u64, end: u64) -> u8",
        "pub fn script_substring(data: [u8], start: u64, end: u64) -> Vec<u8>",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if signature not in source:
            raise SystemExit("substring.blood missing %s" % signature)
        passed += 1
    status_body = source.split("pub fn script_substring_status", 1)[1].split("pub fn script_substring(", 1)[0]
    copy_body = source.split("pub fn script_substring(", 1)[1]
    inverted = "if start > end"
    diff_line = "let diff = end - start"
    cap_line = "if diff > 1000000u64"
    bounds = "if start > data_len || end > data_len"
    if inverted not in status_body or diff_line not in status_body:
        raise SystemExit("status helper missing the inverted-range check")
    if status_body.find(inverted) > status_body.find(diff_line):
        raise SystemExit("status helper subtracts before the inverted-range check")
    if cap_line not in status_body or bounds not in status_body:
        raise SystemExit("status helper missing the span or bounds check")
    if status_body.find(diff_line) > status_body.find(cap_line):
        raise SystemExit("status helper checks the span before diff exists")
    if status_body.find(cap_line) > status_body.find(bounds):
        raise SystemExit("status helper checks bounds before the span cap")
    if "return 1u8" not in status_body or "return 2u8" not in status_body:
        raise SystemExit("status helper missing status 1 or 2")
    if "return 3u8" not in status_body or "return 0u8" not in status_body:
        raise SystemExit("status helper missing status 3 or 0")
    passed += 6
    status_call = "script_substring_status(data.len(), start, end)"
    slice_expr = "data[start..end]"
    if status_call not in copy_body or slice_expr not in copy_body:
        raise SystemExit("script_substring does not copy data[start..end] after the status check")
    if copy_body.find(status_call) > copy_body.find(slice_expr):
        raise SystemExit("script_substring slices before the status check")
    if "let empty: Vec<u8> = []" not in copy_body:
        raise SystemExit("script_substring does not return an empty vec on failure")
    passed += 3
    if source.count("//") != 1:
        raise SystemExit("substring.blood comment count is not 1")
    passed += 1
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    passed += 1
    for token in (
        "crypto/txscript/src/opcodes/mod.rs",
        "2607c4629fe3eddad4e957247c6955358fc96e04",
        "MAX_SCRIPT_ELEMENT_SIZE",
        "1000000",
        "if start > end return 1",
        "if diff > 1000000 return 2",
        "return 3",
        "A diff of 1000000 is allowed",
        "empty slice at the end",
        "start == end == data_len + 1 is status 3",
        "inverted range is status 1",
        "status 2 even when the data is shorter",
        "returns data[start..end]",
        "empty vec otherwise",
        "Do not execute a script",
    ):
        if token not in source:
            raise SystemExit("substring.blood missing %s" % token)
        passed += 1
    for banned in (
        "let mut",
        "TxScriptEngine",
        "execute_opcode",
        "OpSubstr",
    ):
        if banned in source or banned in tests:
            raise SystemExit("package executes a script via %s" % banned)
        passed += 1
    for token in (
        "script_substring_status(4, 1, 3) == 0u8",
        "script_substring_status(4, 0, 0) == 0u8",
        "script_substring_status(4, 0, 4) == 0u8",
        "script_substring_status(4, 4, 4) == 0u8",
        "script_substring_status(4, 5, 5) == 3u8",
        "script_substring_status(4, 3, 1) == 1u8",
        "script_substring_status(0, 0, 1000001) == 2u8",
        "script_substring_status(0, 0, 1000000) == 3u8",
        "script_substring_status(1000000, 0, 1000000) == 0u8",
        "script_substring_status(4, 2, 2) == 0u8",
        "script_substring([1u8, 2, 3, 4], 1, 3)",
        "mid[0] == 2u8",
        "mid[1] == 3u8",
        "script_substring([1u8, 2, 3, 4], 0, 4)",
        "whole[0] == 1u8",
        "whole[3] == 4u8",
        "script_substring([1u8, 2, 3, 4], 0, 0).len() == 0",
        "script_substring([1u8, 2, 3, 4], 4, 4).len() == 0",
        "script_substring([1u8, 2, 3, 4], 5, 5).len() == 0",
        "script_substring([1u8, 2, 3, 4], 3, 1).len() == 0",
        "script_substring([1u8, 2, 3, 4], 2, 2).len() == 0",
        "script_substring(b\"\", 0, 1000001).len() == 0",
        "script_substring(b\"\", 0, 1000000).len() == 0",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
        passed += 1
    for token in (
        "opcodes/mod.rs",
        "2607c4629fe3eddad4e957247c6955358fc96e04",
        "MAX_SCRIPT_ELEMENT_SIZE",
        "1000000",
        "substring",
        "status 1",
        "status 2",
        "status 3",
        "status 0",
        "empty slice at the end",
        "does not execute a script",
        "current_adoption_allowed",
        "live_sync_enabled",
        "status(4, 1, 3)",
        "status(4, 0, 0)",
        "status(4, 0, 4)",
        "status(4, 4, 4)",
        "status(4, 5, 5)",
        "status(4, 3, 1)",
        "status(0, 0, 1000001)",
        "status(0, 0, 1000000)",
        "status(1000000, 0, 1000000)",
        "status(4, 2, 2)",
    ):
        if token not in readme:
            raise SystemExit("readme missing %s" % token)
        passed += 1
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    passed += 1
    print("PASS independent script substring")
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
