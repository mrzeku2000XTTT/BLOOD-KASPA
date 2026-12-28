"""Independent integer oracle for ScriptUnits saturating arithmetic.

Python integers follow pinned Rusty Kaspa v2.3.0:
saturating_add clamps at 2^64-1
saturating_sub clamps at 0
checked_sub is None on underflow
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
SAMPLES = (0, 1, 2, 9999, 10000, 100000, U64_MAX - 1, U64_MAX)
VCVARS = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
CLANG = r"C:\Program Files\LLVM\bin\clang.exe"
SCRATCH = (
    "bk-script-units-vcenv.json",
    "bk-script-units-vcenv-dump.py",
    "bk-script-units-vcenv.cmd",
)


def saturating_add(left, right):
    total = left + right
    if total > U64_MAX:
        return U64_MAX
    return total


def saturating_sub(left, right):
    if left < right:
        return 0
    return left - right


def checked_sub(left, right):
    if left < right:
        return None
    return left - right


def prove():
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    source = (HERE / "units.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    known_add = (
        (0, 0, 0),
        (1, 2, 3),
        (2, 1, 3),
        (U64_MAX, 0, U64_MAX),
        (0, U64_MAX, U64_MAX),
        (U64_MAX, 1, U64_MAX),
        (1, U64_MAX, U64_MAX),
        (U64_MAX, U64_MAX, U64_MAX),
        (U64_MAX - 1, 1, U64_MAX),
        (U64_MAX - 1, 2, U64_MAX),
    )
    known_sub = (
        (0, 0, 0),
        (5, 3, 2),
        (5, 5, 0),
        (3, 5, 0),
        (0, 1, 0),
        (0, U64_MAX, 0),
        (U64_MAX, 0, U64_MAX),
        (U64_MAX, 1, U64_MAX - 1),
        (U64_MAX, U64_MAX, 0),
        (1, U64_MAX, 0),
    )
    known_checked = (
        (0, 0, 0),
        (5, 3, 2),
        (5, 5, 0),
        (U64_MAX, 0, U64_MAX),
        (U64_MAX, 1, U64_MAX - 1),
        (U64_MAX, U64_MAX, 0),
    )
    known_under = (
        (3, 5),
        (0, 1),
        (1, U64_MAX),
        (U64_MAX - 1, U64_MAX),
    )
    for left, right, expected in known_add:
        if saturating_add(left, right) != expected:
            raise SystemExit("add diverged %s %s" % (left, right))
    for left, right, expected in known_sub:
        if saturating_sub(left, right) != expected:
            raise SystemExit("sub diverged %s %s" % (left, right))
    for left, right, expected in known_checked:
        if checked_sub(left, right) != expected:
            raise SystemExit("checked diverged %s %s" % (left, right))
        if saturating_sub(left, right) != expected:
            raise SystemExit("checked and saturating sub diverged %s %s" % (left, right))
    for left, right in known_under:
        if checked_sub(left, right) is not None or saturating_sub(left, right) != 0:
            raise SystemExit("underflow diverged %s %s" % (left, right))
    for left in SAMPLES:
        for right in SAMPLES:
            added = saturating_add(left, right)
            if left + right > U64_MAX:
                if added != U64_MAX:
                    raise SystemExit("sample add clamp diverged")
            elif added != left + right:
                raise SystemExit("sample add exact diverged")
            if left < right:
                if saturating_sub(left, right) != 0 or checked_sub(left, right) is not None:
                    raise SystemExit("sample underflow diverged")
            else:
                difference = left - right
                if saturating_sub(left, right) != difference or checked_sub(left, right) != difference:
                    raise SystemExit("sample difference diverged")
    add_calls = re.findall(r"expect_add\((\d+), (\d+), (\d+)\)", tests)
    sub_calls = re.findall(r"expect_sub\((\d+), (\d+), (\d+)\)", tests)
    checked_calls = re.findall(r"expect_checked\((\d+), (\d+), (\d+)\)", tests)
    under_calls = re.findall(r"expect_underflow\((\d+), (\d+)\)", tests)
    if len(add_calls) < 10 or len(sub_calls) < 10 or len(checked_calls) < 6 or len(under_calls) < 4:
        raise SystemExit("tests are missing vectors")
    for left_text, right_text, sum_text in add_calls:
        if saturating_add(int(left_text), int(right_text)) != int(sum_text):
            raise SystemExit("add vector diverged %s %s" % (left_text, right_text))
    for left_text, right_text, difference_text in sub_calls:
        if saturating_sub(int(left_text), int(right_text)) != int(difference_text):
            raise SystemExit("sub vector diverged %s %s" % (left_text, right_text))
    for left_text, right_text, difference_text in checked_calls:
        if checked_sub(int(left_text), int(right_text)) != int(difference_text):
            raise SystemExit("checked vector diverged %s %s" % (left_text, right_text))
    for left_text, right_text in under_calls:
        if checked_sub(int(left_text), int(right_text)) is not None:
            raise SystemExit("underflow vector accepted %s %s" % (left_text, right_text))
    for token in (
        "pub fn saturating_add(left: u64, right: u64) -> u64",
        "pub fn saturating_sub(left: u64, right: u64) -> u64",
        "pub fn checked_sub(left: u64, right: u64) -> Option<u64>",
        "if right > script_units_max() - left { return script_units_max() }",
        "if left < right { return 0 }",
        "if left < right { return .None }",
        ".Some(left - right)",
        "pub fn script_units_max() -> u64 { 18446744073709551615 }",
    ):
        if token not in source:
            raise SystemExit("units.blood missing %s" % token)
    if source.count("if left < right { return 0 }") != 1:
        raise SystemExit("saturating_sub clamp is not unique")
    if source.count("if left < right { return .None }") != 1:
        raise SystemExit("checked_sub underflow is not unique")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("let mut is rejected by this compiler")
    for banned in (
        "checked_covering_script_units",
        "grams_per_compute_budget_unit",
        "grams_per_sigop_count_unit",
        "to_grams",
        "SigopCount",
    ):
        if banned in source or banned in tests:
            raise SystemExit("other mass arm leaked into this package")
    for token in (
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
        "expect_underflow(0, 1)",
        "expect_add(18446744073709551615, 1, 18446744073709551615)",
        "sample_grid",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    for number in ("9999", "10000", "100000"):
        if number not in tests:
            raise SystemExit("sample literal missing %s" % number)
    if "not an adoption permit" not in readme or "checked_sub" not in readme:
        raise SystemExit("readme missing the scope limit")
    if "checked_covering_script_units" not in readme or "SigopCount" not in readme:
        raise SystemExit("readme must name the excluded mass paths")
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent script-units saturating arithmetic")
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
