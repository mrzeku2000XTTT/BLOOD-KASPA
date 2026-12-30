"""Independent oracle for caller-supplied block mass limit status.

Python checks the pinned comparisons with int ordering. No network and no
mass calculation.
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
    "bk-masslimit-vcenv.json",
    "bk-masslimit-vcenv-dump.py",
    "bk-masslimit-vcenv.cmd",
)

PINS = (
    (0, 0, 0, 0, 0, 0, 0),
    (500000, 500000, 1000000, 500000, 500000, 1000000, 0),
    (500001, 0, 0, 500000, 500000, 1000000, 1),
    (500000, 500001, 0, 500000, 500000, 1000000, 2),
    (500000, 500000, 1000001, 500000, 500000, 1000000, 3),
    (500001, 500001, 1000001, 500000, 500000, 1000000, 1),
    (18446744073709551615, 0, 0, 18446744073709551615, 1, 1, 0),
    (0, 1, 0, 0, 0, 0, 2),
)


def mass_limit_status(compute, storage, transient, compute_limit, storage_limit, transient_limit):
    if compute > compute_limit:
        return 1
    if storage > storage_limit:
        return 2
    if transient > transient_limit:
        return 3
    return 0


def prove():
    passed = 0
    for row in PINS:
        got = mass_limit_status(*row[:6])
        if got != row[6]:
            raise SystemExit("row %s diverged to %s" % (row, got))
        passed += 1
    if mass_limit_status(500000, 500000, 1000000, 500000, 500000, 1000000) != 0:
        raise SystemExit("equal mainnet limits were not inside")
    if mass_limit_status(500001, 500001, 1000001, 500000, 500000, 1000000) != 1:
        raise SystemExit("compute did not outrank the later limits")
    passed += 2
    source = (HERE / "mass_limit_status.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn mass_limit_status(compute: u64, storage: u64, transient: u64, compute_limit: u64, storage_limit: u64, transient_limit: u64) -> u8",
        "if compute > compute_limit",
        "return 1u8",
        "if storage > storage_limit",
        "return 2u8",
        "if transient > transient_limit",
        "return 3u8",
        "return 0u8",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("mass_limit_status.blood missing %s" % token)
    compute_at = source.index("if compute > compute_limit")
    storage_at = source.index("if storage > storage_limit")
    transient_at = source.index("if transient > transient_limit")
    if not (compute_at < storage_at < transient_at):
        raise SystemExit("limit checks are out of order")
    if source.count("//") != 1:
        raise SystemExit("mass_limit_status.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    if "sign" in source:
        raise SystemExit("mass_limit_status.blood contains sign")
    for banned in ("blake2b", "blake3", "std.hash", "std.crypto"):
        if banned in source:
            raise SystemExit("mass_limit_status.blood contains %s" % banned)
    for token in (
        "mass_limit_status(0, 0, 0, 0, 0, 0) == 0u8",
        "mass_limit_status(500000, 500000, 1000000, 500000, 500000, 1000000) == 0u8",
        "mass_limit_status(500001, 0, 0, 500000, 500000, 1000000) == 1u8",
        "mass_limit_status(500000, 500001, 0, 500000, 500000, 1000000) == 2u8",
        "mass_limit_status(500000, 500000, 1000001, 500000, 500000, 1000000) == 3u8",
        "mass_limit_status(500001, 500001, 1000001, 500000, 500000, 1000000) == 1u8",
        "mass_limit_status(18446744073709551615, 0, 0, 18446744073709551615, 1, 1) == 0u8",
        "mass_limit_status(0, 1, 0, 0, 0, 0) == 2u8",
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
        "500000",
        "500001",
        "1000000",
        "1000001",
        "18446744073709551615",
        "0,0,0,0,0,0",
        "0,1,0,0,0,0",
    ):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    if "does not compute a mass and does not admit a block" not in readme:
        raise SystemExit("readme missing the comparison limit")
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent mass limit status")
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
