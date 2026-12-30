"""Independent oracle for ComputeCommit gram prices and allowed script units.

Python checks the pinned products with int multiplication. No network and no
script execution.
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
    "bk-commitunits-vcenv.json",
    "bk-commitunits-vcenv-dump.py",
    "bk-commitunits-vcenv.cmd",
)

FREE = 9999
BUDGET_GRAMS = 100
COUNT_GRAMS = 1000
BUDGET_UNITS = 10000
COUNT_UNITS = 100000


def budget_grams(budget):
    return budget * BUDGET_GRAMS


def count_grams(count):
    return count * COUNT_GRAMS


def budget_units(budget):
    return budget * BUDGET_UNITS


def count_units(count):
    return count * COUNT_UNITS


def budget_allowed(budget):
    return budget_units(budget) + FREE


def count_allowed(count):
    return count_units(count) + FREE


def prove():
    passed = 0
    if FREE != BUDGET_UNITS - 1:
        raise SystemExit("free allowance is not one below a budget unit")
    passed += 1
    budgets = (
        (0, 0, 0, 9999),
        (1, 100, 10000, 19999),
        (10, 1000, 100000, 109999),
        (11, 1100, 110000, 119999),
        (12, 1200, 120000, 129999),
        (65535, 6553500, 655350000, 655359999),
    )
    for budget, grams, units, allowed in budgets:
        if budget_grams(budget) != grams:
            raise SystemExit("budget %s grams diverged" % budget)
        if budget_units(budget) != units:
            raise SystemExit("budget %s script units diverged" % budget)
        if budget_allowed(budget) != allowed:
            raise SystemExit("budget %s allowed units diverged" % budget)
        if allowed != units + FREE:
            raise SystemExit("budget %s allowed units skipped the free allowance" % budget)
        passed += 1
    counts = (
        (0, 0, 0, 9999),
        (1, 1000, 100000, 109999),
        (255, 255000, 25500000, 25509999),
    )
    for count, grams, units, allowed in counts:
        if count_grams(count) != grams:
            raise SystemExit("count %s grams diverged" % count)
        if count_units(count) != units:
            raise SystemExit("count %s script units diverged" % count)
        if count_allowed(count) != allowed:
            raise SystemExit("count %s allowed units diverged" % count)
        if allowed != units + FREE:
            raise SystemExit("count %s allowed units skipped the free allowance" % count)
        passed += 1
    if budget_allowed(65535) != 65535 * 10000 + 9999:
        raise SystemExit("max budget allowed units are not the pinned product")
    if count_allowed(1) != 100000 + 9999:
        raise SystemExit("count 1 allowed units are not 109999")
    passed += 2
    source = (HERE / "commit_script_units.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn free_script_units() -> u64 { FREE_SCRIPT_UNITS }",
        "pub fn compute_budget_grams(budget: u16) -> u64",
        "pub fn sigop_count_grams(count: u8) -> u64",
        "pub fn compute_budget_script_units(budget: u16) -> u64",
        "pub fn sigop_count_script_units(count: u8) -> u64",
        "pub fn compute_budget_allowed_units(budget: u16) -> u64",
        "pub fn sigop_count_allowed_units(count: u8) -> u64",
        "budget.to_u64() * GRAMS_PER_COMPUTE_BUDGET_UNIT",
        "count.to_u64() * GRAMS_PER_SIGOP_COUNT_UNIT",
        "budget.to_u64() * SCRIPT_UNITS_PER_COMPUTE_BUDGET_UNIT",
        "count.to_u64() * SCRIPT_UNITS_PER_SIGOP_COUNT_UNIT",
        "budget.to_u64() * SCRIPT_UNITS_PER_COMPUTE_BUDGET_UNIT + FREE_SCRIPT_UNITS",
        "count.to_u64() * SCRIPT_UNITS_PER_SIGOP_COUNT_UNIT + FREE_SCRIPT_UNITS",
        "priv const GRAMS_PER_COMPUTE_BUDGET_UNIT: u64 = 100",
        "priv const GRAMS_PER_SIGOP_COUNT_UNIT: u64 = 1000",
        "priv const SCRIPT_UNITS_PER_GRAM: u64 = 100",
        "priv const SCRIPT_UNITS_PER_COMPUTE_BUDGET_UNIT: u64 = GRAMS_PER_COMPUTE_BUDGET_UNIT * SCRIPT_UNITS_PER_GRAM",
        "priv const SCRIPT_UNITS_PER_SIGOP_COUNT_UNIT: u64 = GRAMS_PER_SIGOP_COUNT_UNIT * SCRIPT_UNITS_PER_GRAM",
        "priv const FREE_SCRIPT_UNITS: u64 = 9999",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("commit_script_units.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("commit_script_units.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    if "sign" in source:
        raise SystemExit("commit_script_units.blood contains sign")
    for banned in ("blake2b", "blake3", "std.hash", "std.crypto"):
        if banned in source:
            raise SystemExit("commit_script_units.blood contains %s" % banned)
    for token in (
        "free_script_units() == 9999",
        "compute_budget_grams(0) == 0",
        "compute_budget_allowed_units(0) == 9999",
        "sigop_count_allowed_units(0u8) == 9999",
        "compute_budget_grams(1) == 100",
        "compute_budget_script_units(1) == 10000",
        "compute_budget_allowed_units(1) == 19999",
        "compute_budget_allowed_units(10) == 109999",
        "compute_budget_allowed_units(11) == 119999",
        "compute_budget_allowed_units(12) == 129999",
        "compute_budget_grams(65535) == 6553500",
        "compute_budget_script_units(65535) == 655350000",
        "compute_budget_allowed_units(65535) == 655359999",
        "sigop_count_grams(1u8) == 1000",
        "sigop_count_script_units(1u8) == 100000",
        "sigop_count_allowed_units(1u8) == 109999",
        "sigop_count_grams(255u8) == 255000",
        "sigop_count_script_units(255u8) == 25500000",
        "sigop_count_allowed_units(255u8) == 25509999",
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
        "9999",
        "19999",
        "109999",
        "119999",
        "129999",
        "655359999",
        "6553500",
        "655350000",
        "25509999",
        "10000",
        "100000",
    ):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    if "does not encode a transaction" not in readme or "does not choose a version" not in readme:
        raise SystemExit("readme missing the pricing limit")
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent commit script units")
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
