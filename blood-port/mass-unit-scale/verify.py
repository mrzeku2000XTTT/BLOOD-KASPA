"""Independent integer oracle for the mass unit scale.

Python integers follow pinned Rusty Kaspa v2.3.0:
ComputeBudget::to_grams is budget * 100 for budget 0..=65535
Gram to script units is grams * 100 when the product fits in u64
This file does not contact a network and does not execute scripts.
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
U64_MAX = (1 << 64) - 1
MAX_BUDGET = 65535
GRAMS_PER_BUDGET = 100
SCRIPT_UNITS_PER_GRAM = 100
MAX_GRAMS = U64_MAX // SCRIPT_UNITS_PER_GRAM
BUDGET_SAMPLES = (0, 1, 2, 100, 1000, 65534, 65535)
GRAM_SAMPLES = (0, 1, 99, 100, 6553500, MAX_GRAMS, MAX_GRAMS + 1, U64_MAX)
VCVARS = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
CLANG = r"C:\Program Files\LLVM\bin\clang.exe"
SCRATCH = (
    "bk-mass-unit-scale-vcenv.json",
    "bk-mass-unit-scale-vcenv-dump.py",
    "bk-mass-unit-scale-vcenv.cmd",
)


def to_grams(budget):
    if budget > MAX_BUDGET:
        return None
    return budget * GRAMS_PER_BUDGET


def script_units_from_grams(grams):
    if grams > MAX_GRAMS:
        return None
    return grams * SCRIPT_UNITS_PER_GRAM


def prove():
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    source = (HERE / "units.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    if MAX_GRAMS != 184467440737095516:
        raise SystemExit("gram ceiling drifted")
    if MAX_GRAMS * SCRIPT_UNITS_PER_GRAM != 18446744073709551600:
        raise SystemExit("max product drifted")
    if (MAX_GRAMS + 1) * SCRIPT_UNITS_PER_GRAM <= U64_MAX:
        raise SystemExit("overflow boundary drifted")
    if to_grams(65535) != 6553500:
        raise SystemExit("max budget grams drifted")
    known_scale = (
        (0, 0, 0),
        (1, 100, 10000),
        (2, 200, 20000),
        (5, 500, 50000),
        (100, 10000, 1000000),
        (65535, 6553500, 655350000),
    )
    known_grams = (
        (0, 0),
        (1, 100),
        (100, 10000),
        (6553500, 655350000),
        (MAX_GRAMS, 18446744073709551600),
    )
    reject_budget = (65536, 65537, 100000, U64_MAX)
    reject_grams = (MAX_GRAMS + 1, U64_MAX)
    for budget, grams, units in known_scale:
        if to_grams(budget) != grams or script_units_from_grams(grams) != units:
            raise SystemExit("scale diverged %s" % budget)
    for grams, units in known_grams:
        if script_units_from_grams(grams) != units:
            raise SystemExit("grams diverged %s" % grams)
    for budget in reject_budget:
        if to_grams(budget) is not None:
            raise SystemExit("budget accepted %s" % budget)
    for grams in reject_grams:
        if script_units_from_grams(grams) is not None:
            raise SystemExit("grams accepted %s" % grams)
    for budget in BUDGET_SAMPLES:
        grams = to_grams(budget)
        units = script_units_from_grams(grams)
        if grams != budget * 100 or units != budget * 10000:
            raise SystemExit("budget sample diverged %s" % budget)
    for grams in GRAM_SAMPLES:
        units = script_units_from_grams(grams)
        if grams > MAX_GRAMS:
            if units is not None:
                raise SystemExit("gram sample accepted %s" % grams)
        elif units != grams * 100:
            raise SystemExit("gram sample diverged %s" % grams)
    scale_calls = re.findall(r"expect_scale\((\d+), (\d+), (\d+)\)", tests)
    gram_calls = re.findall(r"expect_grams\((\d+), (\d+)\)", tests)
    budget_rejects = re.findall(r"expect_budget_reject\((\d+)\)", tests)
    gram_rejects = re.findall(r"expect_gram_reject\((\d+)\)", tests)
    if len(scale_calls) < 6 or len(gram_calls) < 5 or len(budget_rejects) < 4 or len(gram_rejects) < 2:
        raise SystemExit("tests are missing vectors")
    for budget_text, grams_text, units_text in scale_calls:
        budget = int(budget_text)
        if to_grams(budget) != int(grams_text) or script_units_from_grams(int(grams_text)) != int(units_text):
            raise SystemExit("scale vector diverged %s" % budget_text)
    for grams_text, units_text in gram_calls:
        if script_units_from_grams(int(grams_text)) != int(units_text):
            raise SystemExit("gram vector diverged %s" % grams_text)
    for budget_text in budget_rejects:
        if to_grams(int(budget_text)) is not None:
            raise SystemExit("budget vector accepted %s" % budget_text)
    for grams_text in gram_rejects:
        if script_units_from_grams(int(grams_text)) is not None:
            raise SystemExit("gram vector accepted %s" % grams_text)
    for token in (
        "pub fn to_grams(budget: u64) -> Option<u64>",
        "pub fn script_units_from_grams(grams: u64) -> Option<u64>",
        "if budget > max_compute_budget() { return .None }",
        "if grams > max_grams_fitting_script_units() { return .None }",
        ".Some(budget * grams_per_compute_budget_unit())",
        ".Some(grams * script_units_per_gram())",
        "pub fn grams_per_compute_budget_unit() -> u64 { 100 }",
        "pub fn script_units_per_gram() -> u64 { 100 }",
        "pub fn max_compute_budget() -> u64 { 65535 }",
        "pub fn max_grams_fitting_script_units() -> u64 { 184467440737095516 }",
    ):
        if token not in source:
            raise SystemExit("units.blood missing %s" % token)
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("let mut is rejected by this compiler")
    for banned in (
        "checked_covering_script_units",
        "grams_per_sigop_count_unit",
        "saturating_add",
        "saturating_sub",
        "checked_sub",
        "SigopCount",
        "free_script_units",
    ):
        if banned in source or banned in tests:
            raise SystemExit("other mass arm leaked into this package")
    for token in (
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
        "expect_scale(1, 100, 10000)",
        "expect_scale(65535, 6553500, 655350000)",
        "expect_grams(184467440737095516, 18446744073709551600)",
        "expect_budget_reject(65536)",
        "expect_gram_reject(184467440737095517)",
        "sample_grid",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    if "not an adoption permit" not in readme or "to_grams" not in readme:
        raise SystemExit("readme missing the scope limit")
    if "checked_covering_script_units" not in readme or "SigopCount" not in readme:
        raise SystemExit("readme must name the excluded mass paths")
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent mass unit scale")
    print("PASS source ledger", len(ledger.read_bytes().splitlines()), "files")


def source_ledger():
    rows = []
    for path in sorted(HERE.rglob("*")):
        if not path.is_file():
            continue
        if path.name == "SOURCE-SHA256.txt":
            continue
        if path.suffix == ".pyc" or "__pycache__" in path.parts or ".blood" in path.parts:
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
