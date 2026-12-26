"""Independent oracle for the summed script mass total.

Python checks the pinned version factors. No network and no per-input cap.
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
    "bk-smass-vcenv.json",
    "bk-smass-vcenv-dump.py",
    "bk-smass-vcenv.cmd",
)

COUNT_GRAMS = 1000
BUDGET_GRAMS = 100
COUNT_LIMIT = 18446744073709551
BUDGET_LIMIT = 184467440737095516


def script_mass_from_total(version, total_units):
    if version >= 1:
        if total_units > BUDGET_LIMIT:
            return None
        return total_units * BUDGET_GRAMS
    if total_units > COUNT_LIMIT:
        return None
    return total_units * COUNT_GRAMS


def prove():
    passed = 0
    pins = (
        (0, 0, 0),
        (0, 1, 1000),
        (0, 255, 255000),
        (0, 256, 256000),
        (0, COUNT_LIMIT, 18446744073709551000),
        (0, COUNT_LIMIT + 1, None),
        (1, 0, 0),
        (1, 1, 100),
        (1, 65535, 6553500),
        (1, 65536, 6553600),
        (1, BUDGET_LIMIT, 18446744073709551600),
        (1, BUDGET_LIMIT + 1, None),
        (2, 1, 100),
        (65535, 1, 100),
    )
    for version, total_units, expected in pins:
        got = script_mass_from_total(version, total_units)
        if got != expected:
            raise SystemExit("version %s total %s diverged: %s" % (version, total_units, got))
        passed += 1
    if script_mass_from_total(0, 256) is None:
        raise SystemExit("version 0 rejected 256")
    passed += 1
    if script_mass_from_total(1, 65536) is None:
        raise SystemExit("version 1 rejected 65536")
    passed += 1
    if COUNT_LIMIT * COUNT_GRAMS != 18446744073709551000:
        raise SystemExit("version 0 top product drifted")
    passed += 1
    if (COUNT_LIMIT + 1) * COUNT_GRAMS > 18446744073709551615:
        passed += 1
    else:
        raise SystemExit("version 0 overflow guard is not past u64")
    if BUDGET_LIMIT * BUDGET_GRAMS != 18446744073709551600:
        raise SystemExit("version 1 top product drifted")
    passed += 1
    if (BUDGET_LIMIT + 1) * BUDGET_GRAMS > 18446744073709551615:
        passed += 1
    else:
        raise SystemExit("version 1 overflow guard is not past u64")
    source = (HERE / "script_mass_total.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn script_mass_from_total(version: u16, total_units: u64) -> Option<u64>",
        "if version >= 1",
        "if total_units > BUDGET_LIMIT",
        "return .Some(total_units * BUDGET_GRAMS)",
        "if total_units > COUNT_LIMIT",
        "return .Some(total_units * COUNT_GRAMS)",
        "priv const COUNT_GRAMS: u64 = 1000",
        "priv const BUDGET_GRAMS: u64 = 100",
        "priv const COUNT_LIMIT: u64 = 18446744073709551",
        "priv const BUDGET_LIMIT: u64 = 184467440737095516",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("script_mass_total.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("script_mass_total.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    if "sign" in source:
        raise SystemExit("script_mass_total.blood contains sign")
    for banned in (
        "total_units > 255",
        "total_units > 256",
        "total_units > 65535",
        "total_units > 65536",
        "blake2b",
        "blake3",
        "std.hash",
        "std.crypto",
    ):
        if banned in source:
            raise SystemExit("script_mass_total.blood contains %s" % banned)
    for token in (
        "script_mass_from_total(0, 0)",
        "zero == 0",
        "script_mass_from_total(0, 1)",
        "one == 1000",
        "script_mass_from_total(0, 255)",
        "full_count == 255000",
        "script_mass_from_total(0, 256)",
        "past_count == 256000",
        "script_mass_from_total(0, 18446744073709551)",
        "top == 18446744073709551000",
        "script_mass_from_total(0, 18446744073709552) is .None",
        "script_mass_from_total(1, 0)",
        "script_mass_from_total(1, 1)",
        "one == 100",
        "script_mass_from_total(1, 65535)",
        "full_budget == 6553500",
        "script_mass_from_total(1, 65536)",
        "past_budget == 6553600",
        "script_mass_from_total(1, 184467440737095516)",
        "top == 18446744073709551600",
        "script_mass_from_total(1, 184467440737095517) is .None",
        "script_mass_from_total(2, 1)",
        "next_version == 100",
        "script_mass_from_total(65535, 1)",
        "high_version == 100",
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
        "1000",
        "100",
        "255000",
        "256000",
        "256",
        "65535",
        "6553500",
        "65536",
        "6553600",
        "18446744073709551",
        "18446744073709551000",
        "18446744073709552",
        "184467440737095516",
        "18446744073709551600",
        "184467440737095517",
        "65535",
    ):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    if "does not convert grams into script units" not in readme:
        raise SystemExit("readme missing the gram limit")
    if "does not cap one input" not in readme:
        raise SystemExit("readme missing the input limit")
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent script mass total")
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
