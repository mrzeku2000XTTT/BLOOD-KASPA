"""Independent integer oracle for the SigopCount mass arm.

Python integers follow pinned Rusty Kaspa v2.3.0:
grams = count * 1000
script units = count * 100000
allowed = script units + 9999
count above 255 is None.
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
GRAMS = 1000
PER_GRAM = 100
UNIT = GRAMS * PER_GRAM
FREE = 9999
MAX_COUNT = 255
U64_MAX = (1 << 64) - 1
VCVARS = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
CLANG = r"C:\Program Files\LLVM\bin\clang.exe"
SCRATCH = (
    "bk-sigop-vcenv.json",
    "bk-sigop-vcenv-dump.py",
    "bk-sigop-vcenv.cmd",
)


def grams_of(count):
    if count > MAX_COUNT:
        return None
    return count * GRAMS


def units_of(count):
    if count > MAX_COUNT:
        return None
    return count * UNIT


def allowed_of(count):
    if count > MAX_COUNT:
        return None
    return count * UNIT + FREE


def prove():
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    source = (HERE / "units.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    known = (
        (0, 0, 0, 9999),
        (1, 1000, 100000, 109999),
        (255, 255000, 25500000, 25509999),
    )
    for count, grams, units, allowed in known:
        if grams_of(count) != grams or units_of(count) != units or allowed_of(count) != allowed:
            raise SystemExit("known answer diverged %s" % count)
        if units != grams * PER_GRAM or allowed != units + FREE:
            raise SystemExit("known relation diverged %s" % count)
    if grams_of(256) is not None or units_of(256) is not None or allowed_of(256) is not None:
        raise SystemExit("count 256 accepted")
    if UNIT != 100000 or FREE != 9999 or MAX_COUNT != 255:
        raise SystemExit("constants drifted")
    for count in range(MAX_COUNT + 1):
        grams = grams_of(count)
        units = units_of(count)
        allowed = allowed_of(count)
        if grams != count * GRAMS or units != count * UNIT or allowed != units + FREE:
            raise SystemExit("u8 sweep diverged %s" % count)
        if units != grams * PER_GRAM:
            raise SystemExit("gram to script unit relation diverged")
    for count in (256, 257, 1000, 65535, 65536, U64_MAX):
        if grams_of(count) is not None or units_of(count) is not None or allowed_of(count) is not None:
            raise SystemExit("overflow accepted %s" % count)
    gram_calls = re.findall(r"expect_grams\((\d+), (\d+)\)", tests)
    unit_calls = re.findall(r"expect_units\((\d+), (\d+)\)", tests)
    allow_calls = re.findall(r"expect_allowed\((\d+), (\d+)\)", tests)
    none_calls = re.findall(r"expect_none\((\d+)\)", tests)
    if len(gram_calls) < 3 or len(unit_calls) < 3 or len(allow_calls) < 3 or len(none_calls) < 2:
        raise SystemExit("tests are missing vectors")
    for count_text, grams_text in gram_calls:
        if grams_of(int(count_text)) != int(grams_text):
            raise SystemExit("grams vector diverged %s" % count_text)
    for count_text, units_text in unit_calls:
        if units_of(int(count_text)) != int(units_text):
            raise SystemExit("script unit vector diverged %s" % count_text)
    for count_text, allowed_text in allow_calls:
        if allowed_of(int(count_text)) != int(allowed_text):
            raise SystemExit("allowed vector diverged %s" % count_text)
    for count_text in none_calls:
        count = int(count_text)
        if grams_of(count) is not None:
            raise SystemExit("none vector accepted %s" % count_text)
    for token in (
        "if count > max_sigop_count() { return .None }",
        ".Some(count * grams_per_sigop_count_unit())",
        ".Some(count * script_units_per_sigop_count_unit())",
        ".Some(count * script_units_per_sigop_count_unit() + free_script_units_per_input())",
        "pub fn to_grams(count: u64) -> Option<u64>",
        "pub fn script_units(count: u64) -> Option<u64>",
        "pub fn allowed_script_units(count: u64) -> Option<u64>",
    ):
        if token not in source:
            raise SystemExit("units.blood missing %s" % token)
    if source.count("if count > max_sigop_count() { return .None }") != 3:
        raise SystemExit("reject path is not on every conversion")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("let mut is rejected by this compiler")
    if "checked_covering_script_units" in source or "grams_per_compute_budget_unit" in source:
        raise SystemExit("compute-budget arm leaked into this package")
    for token in (
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
        "expect_none(256)",
        "every_u8_and_reject",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    if "not script execution" not in readme or "not an adoption permit" not in readme:
        raise SystemExit("readme missing the scope limit")
    if "checked_covering_script_units" not in readme:
        raise SystemExit("readme must name the excluded compute-budget path")
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent sigop-count grams")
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
