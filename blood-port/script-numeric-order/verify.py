"""Independent oracle for numeric opcode results.

Boolean opcodes treat every nonzero i64 as true. Within uses an
exclusive upper bound. Python checks those pins. It does not execute
a script. No network.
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
    "bk-order-vcenv.json",
    "bk-order-vcenv-dump.py",
    "bk-order-vcenv.cmd",
)
I64_MIN = -9223372036854775808
I64_MAX = 9223372036854775807


def flag(ok):
    return 1 if ok else 0


def op_not(value):
    return flag(value == 0)


def op_0notequal(value):
    return flag(value != 0)


def op_booland(left, right):
    return flag(left != 0 and right != 0)


def op_boolor(left, right):
    return flag(left != 0 or right != 0)


def op_numequal(left, right):
    return flag(left == right)


def op_numnotequal(left, right):
    return flag(left != right)


def op_lessthan(left, right):
    return flag(left < right)


def op_greaterthan(left, right):
    return flag(left > right)


def op_lessthanorequal(left, right):
    return flag(left <= right)


def op_greaterthanorequal(left, right):
    return flag(left >= right)


def op_min(left, right):
    if left <= right:
        return left
    return right


def op_max(left, right):
    if left >= right:
        return left
    return right


def op_within(value, lower, upper):
    return flag(value >= lower and value < upper)


def prove():
    passed = 0
    unary = (
        (op_not, 0, 1),
        (op_not, 1, 0),
        (op_not, -1, 0),
        (op_not, I64_MIN, 0),
        (op_not, I64_MAX, 0),
        (op_0notequal, 0, 0),
        (op_0notequal, 1, 1),
        (op_0notequal, -5, 1),
        (op_0notequal, I64_MIN, 1),
    )
    binary = (
        (op_booland, 1, 2, 1),
        (op_booland, 0, 1, 0),
        (op_booland, -1, -2, 1),
        (op_booland, 0, 0, 0),
        (op_booland, I64_MIN, I64_MAX, 1),
        (op_boolor, 0, 0, 0),
        (op_boolor, 0, 1, 1),
        (op_boolor, -1, 0, 1),
        (op_numequal, 3, 3, 1),
        (op_numequal, 3, 4, 0),
        (op_numequal, I64_MIN, I64_MIN, 1),
        (op_numequal, I64_MIN, I64_MAX, 0),
        (op_numnotequal, 3, 3, 0),
        (op_numnotequal, 3, 4, 1),
        (op_lessthan, 1, 2, 1),
        (op_lessthan, 2, 2, 0),
        (op_lessthan, 3, 2, 0),
        (op_lessthan, I64_MIN, I64_MAX, 1),
        (op_greaterthan, 2, 1, 1),
        (op_greaterthan, 2, 2, 0),
        (op_greaterthan, I64_MAX, I64_MIN, 1),
        (op_lessthanorequal, 2, 2, 1),
        (op_lessthanorequal, 3, 2, 0),
        (op_greaterthanorequal, 2, 2, 1),
        (op_greaterthanorequal, 1, 2, 0),
        (op_min, 3, 5, 3),
        (op_min, 5, 3, 3),
        (op_min, -1, -5, -5),
        (op_min, 4, 4, 4),
        (op_min, I64_MIN, I64_MAX, I64_MIN),
        (op_max, 3, 5, 5),
        (op_max, -1, -5, -1),
        (op_max, 4, 4, 4),
        (op_max, I64_MIN, 0, 0),
    )
    within = (
        (5, 5, 7, 1),
        (6, 5, 7, 1),
        (7, 5, 7, 0),
        (4, 5, 7, 0),
        (-1, -1, 0, 1),
        (0, -1, 0, 0),
        (I64_MIN, I64_MIN, I64_MAX, 1),
        (I64_MAX, I64_MIN, I64_MAX, 0),
        (I64_MIN, I64_MIN, I64_MIN, 0),
    )
    for fn, value, expected in unary:
        if fn(value) != expected:
            raise SystemExit("unary diverged for %s" % value)
        passed += 1
    for fn, left, right, expected in binary:
        if fn(left, right) != expected:
            raise SystemExit("binary diverged for %s %s" % (left, right))
        passed += 1
    for value, lower, upper, expected in within:
        if op_within(value, lower, upper) != expected:
            raise SystemExit("within diverged for %s" % value)
        passed += 1
    source = (HERE / "order.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn script_op_not(value: i64) -> i64",
        "pub fn script_op_0notequal(value: i64) -> i64",
        "pub fn script_op_booland(left: i64, right: i64) -> i64",
        "pub fn script_op_boolor(left: i64, right: i64) -> i64",
        "pub fn script_op_numequal(left: i64, right: i64) -> i64",
        "pub fn script_op_numnotequal(left: i64, right: i64) -> i64",
        "pub fn script_op_lessthan(left: i64, right: i64) -> i64",
        "pub fn script_op_greaterthan(left: i64, right: i64) -> i64",
        "pub fn script_op_lessthanorequal(left: i64, right: i64) -> i64",
        "pub fn script_op_greaterthanorequal(left: i64, right: i64) -> i64",
        "pub fn script_op_min(left: i64, right: i64) -> i64",
        "if left <= right",
        "pub fn script_op_max(left: i64, right: i64) -> i64",
        "if left >= right",
        "pub fn script_op_within(value: i64, lower: i64, upper: i64) -> i64",
        "(value >= lower) && (value < upper)",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("order.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("order.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    for banned in ("dstack", "secp", "sign", "NumEqualVerify"):
        if banned in source:
            raise SystemExit("order.blood contains %s" % banned)
    for token in (
        "script_op_not(0i64) == 1i64",
        "script_op_not(-1i64) == 0i64",
        "script_op_not(std.i64.MIN) == 0i64",
        "script_op_0notequal(0i64) == 0i64",
        "script_op_0notequal(-5i64) == 1i64",
        "script_op_booland(-1i64, -2i64) == 1i64",
        "script_op_booland(0i64, 0i64) == 0i64",
        "script_op_boolor(0i64, 0i64) == 0i64",
        "script_op_numequal(std.i64.MIN, std.i64.MIN) == 1i64",
        "script_op_numnotequal(3i64, 4i64) == 1i64",
        "script_op_lessthan(2i64, 2i64) == 0i64",
        "script_op_lessthan(std.i64.MIN, std.i64.MAX) == 1i64",
        "script_op_greaterthan(std.i64.MAX, std.i64.MIN) == 1i64",
        "script_op_lessthanorequal(2i64, 2i64) == 1i64",
        "script_op_greaterthanorequal(1i64, 2i64) == 0i64",
        "script_op_min(-1i64, -5i64) == -5i64",
        "script_op_min(4i64, 4i64) == 4i64",
        "script_op_min(std.i64.MIN, std.i64.MAX) == std.i64.MIN",
        "script_op_max(std.i64.MIN, 0i64) == 0i64",
        "script_op_within(5i64, 5i64, 7i64) == 1i64",
        "script_op_within(7i64, 5i64, 7i64) == 0i64",
        "script_op_within(std.i64.MAX, std.i64.MIN, std.i64.MAX) == 0i64",
        "script_op_within(std.i64.MIN, std.i64.MIN, std.i64.MIN) == 0i64",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    if "not a script engine" not in readme or "not a signer" not in readme:
        raise SystemExit("readme missing the scope limit")
    if "do not read a stack" not in readme:
        raise SystemExit("readme missing the stack limit")
    if "0x9d" not in readme:
        raise SystemExit("readme missing the excluded verify opcode")
    if "current_adoption_allowed" not in readme or "live_sync_enabled" not in readme:
        raise SystemExit("readme missing the closed gates")
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent script numeric order")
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
