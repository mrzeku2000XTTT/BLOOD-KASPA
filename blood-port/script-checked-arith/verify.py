"""Independent oracle for txscript checked i64 arithmetic.

Python checks the same overflow rules as the numeric opcodes in
crypto/txscript/src/opcodes/mod.rs at
2607c4629fe3eddad4e957247c6955358fc96e04. No script is executed.
No network.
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
    "bk-arith-vcenv.json",
    "bk-arith-vcenv-dump.py",
    "bk-arith-vcenv.cmd",
)

MIN = -9223372036854775808
MAX = 9223372036854775807

PINS = (
    ("add", 1, 2, 3),
    ("add", MAX, 1, None),
    ("add", MIN, -1, None),
    ("add", -1, 1, 0),
    ("sub", 0, 1, -1),
    ("sub", MIN, 1, None),
    ("sub", MAX, -1, None),
    ("sub", MIN, MIN, 0),
    ("mul", 2, 3, 6),
    ("mul", -2, 3, -6),
    ("mul", MAX, 2, None),
    ("mul", MIN, -1, None),
    ("mul", MIN, 1, MIN),
    ("mul", MIN, 0, 0),
    ("div", 7, 2, 3),
    ("div", -7, 2, -3),
    ("div", 7, -2, -3),
    ("div", -7, -2, 3),
    ("div", 1, 0, None),
    ("div", MIN, -1, None),
    ("rem", 7, 2, 1),
    ("rem", -7, 2, -1),
    ("rem", 7, -2, 1),
    ("rem", -7, -2, -1),
    ("rem", 1, 0, None),
    ("rem", MIN, -1, None),
    ("neg", 5, None, -5),
    ("neg", 0, None, 0),
    ("neg", MIN, None, None),
    ("abs", -5, None, 5),
    ("abs", 5, None, 5),
    ("abs", 0, None, 0),
    ("abs", MIN, None, None),
)


def fits(value):
    return MIN <= value <= MAX


def trunc_div(a, b):
    if b == 0 or (a == MIN and b == -1):
        raise SystemExit("oracle divided outside i64")
    magnitude = abs(a) // abs(b)
    if (a < 0) != (b < 0):
        return -magnitude
    return magnitude


def script_checked_add(a, b):
    if b > 0 and a > MAX - b:
        return None
    if b < 0 and a < MIN - b:
        return None
    return a + b


def script_checked_sub(a, b):
    if b > 0 and a < MIN + b:
        return None
    if b < 0 and a > MAX + b:
        return None
    return a - b


def script_checked_mul(a, b):
    if a > 0:
        if b > 0:
            if a > trunc_div(MAX, b):
                return None
        elif b < 0 and b < trunc_div(MIN, a):
            return None
    elif a < 0:
        if b > 0:
            if a < trunc_div(MIN, b):
                return None
        elif b < 0 and a < trunc_div(MAX, b):
            return None
    return a * b


def script_checked_div(a, b):
    if b == 0 or (a == MIN and b == -1):
        return None
    return trunc_div(a, b)


def script_checked_rem(a, b):
    if b == 0 or (a == MIN and b == -1):
        return None
    return a - trunc_div(a, b) * b


def script_checked_neg(a):
    if a == MIN:
        return None
    return -a


def script_checked_abs(a):
    if a < 0:
        return script_checked_neg(a)
    return a


def math_add(a, b):
    value = a + b
    if not fits(value):
        return None
    return value


def math_sub(a, b):
    value = a - b
    if not fits(value):
        return None
    return value


def math_mul(a, b):
    value = a * b
    if not fits(value):
        return None
    return value


def call(kind, a, b):
    if kind == "add":
        return script_checked_add(a, b)
    if kind == "sub":
        return script_checked_sub(a, b)
    if kind == "mul":
        return script_checked_mul(a, b)
    if kind == "div":
        return script_checked_div(a, b)
    if kind == "rem":
        return script_checked_rem(a, b)
    if kind == "neg":
        return script_checked_neg(a)
    if kind == "abs":
        return script_checked_abs(a)
    raise SystemExit("unknown op %s" % kind)


def edges():
    return (
        MIN,
        MIN + 1,
        -4611686018427387904,
        -3,
        -2,
        -1,
        0,
        1,
        2,
        3,
        4611686018427387903,
        4611686018427387904,
        MAX - 1,
        MAX,
    )


def prove():
    passed = 0
    if MIN != -9223372036854775808 or MAX != 9223372036854775807:
        raise SystemExit("i64 bounds diverged")
    passed += 1
    for kind, a, b, expected in PINS:
        got = call(kind, a, b)
        if got != expected:
            raise SystemExit("%s pin diverged for %s %s: %s" % (kind, a, b, got))
        passed += 1
    if script_checked_sub(MIN, MIN) != 0:
        raise SystemExit("sub(min, min) was not 0")
    if script_checked_add(MIN, 0) != MIN or script_checked_add(0, MIN) != MIN:
        raise SystemExit("add of zero diverged at the bound")
    passed += 2
    # neg(min) is none, so sub cannot be add(a, neg(b)) for b = min.
    if script_checked_neg(MIN) is not None:
        raise SystemExit("neg(min) fit in i64")
    if script_checked_sub(-1, MIN) != MAX:
        raise SystemExit("sub(-1, min) was not max")
    if script_checked_sub(0, MIN) is not None:
        raise SystemExit("sub(0, min) fit in i64")
    passed += 3
    for a in edges():
        for b in edges():
            if script_checked_add(a, b) != math_add(a, b):
                raise SystemExit("add guard diverged for %s %s" % (a, b))
            if script_checked_sub(a, b) != math_sub(a, b):
                raise SystemExit("sub guard diverged for %s %s" % (a, b))
            if script_checked_mul(a, b) != math_mul(a, b):
                raise SystemExit("mul guard diverged for %s %s" % (a, b))
            math_div = None if b == 0 or (a == MIN and b == -1) else trunc_div(a, b)
            if script_checked_div(a, b) != math_div:
                raise SystemExit("div guard diverged for %s %s" % (a, b))
            if math_div is None:
                math_rem = None
            else:
                math_rem = a - math_div * b
            if script_checked_rem(a, b) != math_rem:
                raise SystemExit("rem guard diverged for %s %s" % (a, b))
            passed += 5
            if math_div is not None and math_div * b + math_rem != a:
                raise SystemExit("div rem identity failed for %s %s" % (a, b))
            passed += 1
        neg = None if a == MIN else -a
        if script_checked_neg(a) != neg:
            raise SystemExit("neg guard diverged for %s" % a)
        abs_value = None if a == MIN else abs(a)
        if script_checked_abs(a) != abs_value:
            raise SystemExit("abs guard diverged for %s" % a)
        passed += 2
    source = (HERE / "arith.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for signature in (
        "pub fn script_checked_add(a: i64, b: i64) -> Option<i64>",
        "pub fn script_checked_sub(a: i64, b: i64) -> Option<i64>",
        "pub fn script_checked_mul(a: i64, b: i64) -> Option<i64>",
        "pub fn script_checked_div(a: i64, b: i64) -> Option<i64>",
        "pub fn script_checked_rem(a: i64, b: i64) -> Option<i64>",
        "pub fn script_checked_neg(a: i64) -> Option<i64>",
        "pub fn script_checked_abs(a: i64) -> Option<i64>",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if signature not in source:
            raise SystemExit("arith.blood missing %s" % signature)
        passed += 1
    if source.count("//") != 1:
        raise SystemExit("arith.blood comment count is not 1")
    passed += 1
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    passed += 1
    for token in (
        "crypto/txscript/src/opcodes/mod.rs",
        "2607c4629fe3eddad4e957247c6955358fc96e04",
        "-9223372036854775808",
        "9223372036854775807",
        "if b > 0 && a > SCRIPT_I64_MAX - b",
        "if b < 0 && a < SCRIPT_I64_MIN - b",
        "if b > 0 && a < SCRIPT_I64_MIN + b",
        "if b < 0 && a > SCRIPT_I64_MAX + b",
        "return .None",
        "return .Some(a + b)",
        "return .Some(a - b)",
        "return .Some(a * b)",
        "return .Some(a / b)",
        "return .Some(a % b)",
        "return .Some(-a)",
        "return script_checked_neg(a)",
        "Do not wrap",
        "Do not execute a script",
    ):
        if token not in source:
            raise SystemExit("arith.blood missing %s" % token)
        passed += 1
    for banned in (
        "let mut",
        "wrapping_add",
        "wrapping_sub",
        "wrapping_mul",
        "wrapping_neg",
        "@overflow",
        "TxScriptEngine",
        ".checked_add",
        ".checked_sub",
        ".checked_mul",
        ".checked_div",
        ".checked_rem",
        ".checked_neg",
        ".checked_abs",
    ):
        if banned in source or banned in tests:
            raise SystemExit("package uses %s" % banned)
        passed += 1
    for token in (
        "script_checked_add(1, 2) is .Some(3)",
        "script_checked_add(max, 1) is .None",
        "script_checked_add(min, -1) is .None",
        "script_checked_add(-1, 1) is .Some(0)",
        "script_checked_sub(0, 1) is .Some(-1)",
        "script_checked_sub(min, 1) is .None",
        "script_checked_sub(max, -1) is .None",
        "script_checked_sub(min, min) is .Some(0)",
        "script_checked_mul(2, 3) is .Some(6)",
        "script_checked_mul(-2, 3) is .Some(-6)",
        "script_checked_mul(max, 2) is .None",
        "script_checked_mul(min, -1) is .None",
        "script_checked_mul(min, 1) is .Some(kept) && kept == min",
        "script_checked_div(7, 2) is .Some(3)",
        "script_checked_div(-7, 2) is .Some(-3)",
        "script_checked_div(7, -2) is .Some(-3)",
        "script_checked_div(-7, -2) is .Some(3)",
        "script_checked_div(1, 0) is .None",
        "script_checked_div(min, -1) is .None",
        "script_checked_rem(7, 2) is .Some(1)",
        "script_checked_rem(-7, 2) is .Some(-1)",
        "script_checked_rem(7, -2) is .Some(1)",
        "script_checked_rem(-7, -2) is .Some(-1)",
        "script_checked_rem(1, 0) is .None",
        "script_checked_rem(min, -1) is .None",
        "script_checked_neg(5) is .Some(-5)",
        "script_checked_neg(0) is .Some(0)",
        "script_checked_neg(min) is .None",
        "script_checked_abs(-5) is .Some(5)",
        "script_checked_abs(5) is .Some(5)",
        "script_checked_abs(0) is .Some(0)",
        "script_checked_abs(min) is .None",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
        passed += 1
    lines = readme.splitlines()
    if not any("not a script engine" in line and "not a signer" not in line for line in lines):
        raise SystemExit("readme splits or omits not a script engine")
    if not any("not a signer" in line and "not a script engine" not in line for line in lines):
        raise SystemExit("readme splits or omits not a signer")
    passed += 2
    for token in (
        "opcodes/mod.rs",
        "2607c4629fe3eddad4e957247c6955358fc96e04",
        "-9223372036854775808",
        "9223372036854775807",
        "script_checked_add",
        "script_checked_sub",
        "script_checked_mul",
        "script_checked_div",
        "script_checked_rem",
        "script_checked_neg",
        "script_checked_abs",
        "current_adoption_allowed",
        "live_sync_enabled",
        "sub(min, min)",
        "min % -1",
        "add(1, 2)",
        "abs(min)",
    ):
        if token not in readme:
            raise SystemExit("readme missing %s" % token)
        passed += 1
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    passed += 1
    print("PASS independent script checked arith")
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
