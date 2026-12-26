"""Independent oracle for ScriptUnits saturating add, saturating sub, and checked sub.

Python checks the pinned u64 results with integer arithmetic. No network.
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
    "bk-suarith-vcenv.json",
    "bk-suarith-vcenv-dump.py",
    "bk-suarith-vcenv.cmd",
)
LIMIT = 18446744073709551615


def saturating_add(left, right):
    if right > LIMIT - left:
        return LIMIT
    return left + right


def saturating_sub(left, right):
    if left < right:
        return 0
    return left - right


def checked_sub(left, right):
    if left < right:
        return None
    return left - right


def prove():
    passed = 0
    add_pins = (
        (1, 2, 3),
        (LIMIT, 1, LIMIT),
        (LIMIT, LIMIT, LIMIT),
        (0, 0, 0),
        (LIMIT - 1, 1, LIMIT),
    )
    for left, right, expected in add_pins:
        got = saturating_add(left, right)
        if got != expected:
            raise SystemExit("saturating add %s %s diverged: %s" % (left, right, got))
        passed += 1
    sub_pins = (
        (5, 3, 2),
        (0, 1, 0),
        (3, 5, 0),
        (0, 0, 0),
        (5, 5, 0),
    )
    for left, right, expected in sub_pins:
        got = saturating_sub(left, right)
        if got != expected:
            raise SystemExit("saturating sub %s %s diverged: %s" % (left, right, got))
        passed += 1
    checked_pins = (
        (5, 3, 2),
        (0, 0, 0),
        (3, 5, None),
        (0, 1, None),
    )
    for left, right, expected in checked_pins:
        got = checked_sub(left, right)
        if got != expected:
            raise SystemExit("checked sub %s %s diverged: %s" % (left, right, got))
        passed += 1
    source = (HERE / "script_units_arith.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn script_units_saturating_add(left: u64, right: u64) -> u64",
        "pub fn script_units_saturating_sub(left: u64, right: u64) -> u64",
        "pub fn script_units_checked_sub(left: u64, right: u64) -> Option<u64>",
        "if right > SCRIPT_UNITS_LIMIT - left",
        "return left + right",
        "if left < right",
        "return left - right",
        "return .None",
        "return .Some(left - right)",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("script_units_arith.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("script_units_arith.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    if "sign" in source:
        raise SystemExit("script_units_arith.blood contains sign")
    for banned in (
        "blake2b",
        "blake3",
        "std.hash",
        "std.crypto",
    ):
        if banned in source:
            raise SystemExit("script_units_arith.blood contains %s" % banned)
    for token in (
        "script_units_saturating_add(1, 2) == 3",
        "script_units_saturating_add(18446744073709551615, 1) == 18446744073709551615",
        "script_units_saturating_add(18446744073709551615, 18446744073709551615) == 18446744073709551615",
        "script_units_saturating_sub(5, 3) == 2",
        "script_units_saturating_sub(0, 1) == 0",
        "script_units_saturating_sub(3, 5) == 0",
        "script_units_checked_sub(5, 3)",
        "script_units_checked_sub(0, 0)",
        "script_units_checked_sub(3, 5) is .None",
        "script_units_checked_sub(0, 1) is .None",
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
    for pin in ("3", "2", "18446744073709551615"):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent script units arith")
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
