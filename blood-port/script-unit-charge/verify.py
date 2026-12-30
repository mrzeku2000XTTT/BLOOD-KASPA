"""Independent oracle for the script unit charge.

Python checks the pinned meter arithmetic. No network.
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
    "bk-sucharge-vcenv.json",
    "bk-sucharge-vcenv-dump.py",
    "bk-sucharge-vcenv.cmd",
)

UNIT_LIMIT = 18446744073709551615


def script_unit_charge(limit, remaining, charge):
    if remaining > limit:
        return (False, remaining, 0)
    if charge > remaining:
        overflow = charge - remaining
        if overflow > UNIT_LIMIT - limit:
            return (False, remaining, UNIT_LIMIT)
        return (False, remaining, limit + overflow)
    next_remaining = remaining - charge
    return (True, next_remaining, limit - next_remaining)


def prove():
    passed = 0
    pins = (
        (250, 250, 200, True, 50, 200),
        (250, 50, 100, False, 50, 300),
        (100, 100, 60, True, 40, 60),
        (100, 40, UNIT_LIMIT, False, 40, UNIT_LIMIT),
        (100, 100, UNIT_LIMIT, False, 100, UNIT_LIMIT),
        (20, 20, 7, True, 13, 7),
        (20, 13, 0, True, 13, 7),
        (20, 13, 9, True, 4, 16),
        (0, 0, 0, True, 0, 0),
        (0, 0, 1, False, 0, 1),
        (20, 13, 13, True, 0, 20),
        (5, 9, 1, False, 9, 0),
        (UNIT_LIMIT, UNIT_LIMIT, 1, True, UNIT_LIMIT - 1, 1),
        (UNIT_LIMIT, 1, UNIT_LIMIT, False, 1, UNIT_LIMIT),
    )
    for limit, remaining, charge, fit, left, used in pins:
        got = script_unit_charge(limit, remaining, charge)
        if got != (fit, left, used):
            raise SystemExit("charge %s diverged: %s" % ((limit, remaining, charge), got))
        passed += 1
    source = (HERE / "script_unit_charge.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn script_unit_charge(limit: u64, remaining: u64, charge: u64) -> ScriptUnitCharge",
        "if remaining > limit",
        "if charge > remaining",
        "if overflow > UNIT_LIMIT - limit",
        "used: UNIT_LIMIT",
        "used: limit + overflow",
        "used: limit - next",
        "priv const UNIT_LIMIT: u64 = 18446744073709551615",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("script_unit_charge.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("script_unit_charge.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    if "sign" in source:
        raise SystemExit("script_unit_charge.blood contains sign")
    if "\r" in source or "\r" in tests or "\r" in readme:
        raise SystemExit("package text contains CR")
    for token in (
        "script_unit_charge(250u64, 250u64, 200u64)",
        "fit_200.used == 200",
        "script_unit_charge(250u64, 50u64, 100u64)",
        "over_100.used == 300",
        "script_unit_charge(100u64, 40u64, 18446744073709551615u64)",
        "script_unit_charge(20u64, 13u64, 0u64)",
        "script_unit_charge(20u64, 13u64, 13u64)",
        "script_unit_charge(5u64, 9u64, 1u64)",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    scope = "not a script engine and not a signer"
    if not any(scope in line for line in readme.splitlines()):
        raise SystemExit("readme scope limit is not one line")
    if "does not run a script" not in readme:
        raise SystemExit("readme missing the script limit")
    for pin in ("250", "300", "18446744073709551615", "0"):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent script unit charge")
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
