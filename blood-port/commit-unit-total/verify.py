"""Independent oracle for the summed compute-commit units.

Python checks the pinned per-input caps and sum. No network and no gram price.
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
    "bk-unittot-vcenv.json",
    "bk-unittot-vcenv-dump.py",
    "bk-unittot-vcenv.cmd",
)

SIGOP_CAP = 255
BUDGET_CAP = 65535
UNIT_LIMIT = 18446744073709551615


def commit_unit_total(version, units):
    cap = BUDGET_CAP if version >= 1 else SIGOP_CAP
    total = 0
    for unit in units:
        if unit > cap:
            return None
        if total > UNIT_LIMIT - unit:
            return None
        total += unit
    return total


def prove():
    passed = 0
    pins = (
        (0, (), 0),
        (0, (0,), 0),
        (0, (1, 2), 3),
        (0, (255,), 255),
        (0, (255, 1), 256),
        (0, (255, 255), 510),
        (1, (), 0),
        (1, (1, 2), 3),
        (1, (65535,), 65535),
        (1, (65535, 1), 65536),
        (1, (65535, 65535), 131070),
        (65535, (1,), 1),
    )
    for version, units, expected in pins:
        got = commit_unit_total(version, units)
        if got != expected:
            raise SystemExit("units %s %s diverged" % (version, units))
        passed += 1
    rejects = (
        (0, (256,)),
        (0, (255, 256)),
        (1, (65536,)),
        (1, (1, 65536)),
    )
    for version, units in rejects:
        if commit_unit_total(version, units) is not None:
            raise SystemExit("units %s %s were accepted" % (version, units))
        passed += 1
    source = (HERE / "commit_unit_total.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn commit_unit_total(version: u16, units: [u64]) -> Option<u64>",
        "let cap: u64 = SIGOP_CAP",
        "if version >= 1",
        "cap = BUDGET_CAP",
        "if unit > cap",
        "if total > UNIT_LIMIT - unit",
        "total = total + unit",
        "priv const SIGOP_CAP: u64 = 255",
        "priv const BUDGET_CAP: u64 = 65535",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("commit_unit_total.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("commit_unit_total.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    if "sign" in source:
        raise SystemExit("commit_unit_total.blood contains sign")
    for banned in ("blake2b", "blake3", "std.hash", "std.crypto", "* 100", "* 1000"):
        if banned in source:
            raise SystemExit("commit_unit_total.blood contains %s" % banned)
    for token in (
        "let empty: [u64] = []",
        "commit_unit_total(0, empty)",
        "zero == 0",
        "commit_unit_total(1, empty)",
        "none_budget == 0",
        "commit_unit_total(0, [1u64, 2])",
        "pair == 3",
        "commit_unit_total(0, [255u64])",
        "top_count == 255",
        "commit_unit_total(0, [255u64, 1])",
        "over_one == 256",
        "commit_unit_total(0, [255u64, 255])",
        "two_counts == 510",
        "commit_unit_total(1, [1u64, 2])",
        "budgets == 3",
        "commit_unit_total(1, [65535u64])",
        "top_budget == 65535",
        "commit_unit_total(1, [65535u64, 1])",
        "wide_budget == 65536",
        "commit_unit_total(65535, [1u64])",
        "high_version == 1",
        "commit_unit_total(0, [256u64]) == .None",
        "commit_unit_total(0, [255u64, 256]) == .None",
        "commit_unit_total(1, [65536u64]) == .None",
        "commit_unit_total(1, [1u64, 65536]) == .None",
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
    for pin in ("510", "256", "65536", "65535"):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    if "does not price grams" not in readme:
        raise SystemExit("readme missing the gram limit")
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent commit unit total")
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
