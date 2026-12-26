"""Independent oracle for the sigop unit charge.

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
    "bk-sigchg-vcenv.json",
    "bk-sigchg-vcenv-dump.py",
    "bk-sigchg-vcenv.cmd",
)

UNIT_LIMIT = 18446744073709551615
SIGOP_CAP = 65535


def sigop_unit_charge(limit, remaining, sigops, price, count):
    if price != 0 and count > UNIT_LIMIT // price:
        charge = UNIT_LIMIT
    else:
        charge = count * price
    if remaining > limit:
        return (False, remaining, 0, sigops)
    if charge > remaining:
        overflow = charge - remaining
        if overflow > UNIT_LIMIT - limit:
            return (False, remaining, UNIT_LIMIT, sigops)
        return (False, remaining, limit + overflow, sigops)
    next_remaining = remaining - charge
    summed = sigops + count
    next_sigops = SIGOP_CAP if summed >= SIGOP_CAP else summed
    return (True, next_remaining, limit - next_remaining, next_sigops)


def prove():
    passed = 0
    pins = (
        (250, 250, 0, 100, 2, True, 50, 200, 2),
        (250, 50, 2, 100, 1, False, 50, 300, 2),
        (0, 0, 0, 0, 65535, True, 0, 0, 65535),
        (0, 0, 65535, 0, 1, True, 0, 0, 65535),
        (5, 9, 3, 1, 1, False, 9, 0, 3),
        (100, 100, 4, 10, 3, True, 70, 30, 7),
        (250, 250, 65534, 1, 2, True, 248, 2, 65535),
        (100, 100, 0, UNIT_LIMIT, 2, False, 100, UNIT_LIMIT, 0),
        (20, 20, 1, 0, 0, True, 20, 0, 1),
    )
    for row in pins:
        got = sigop_unit_charge(*row[:5])
        if got != row[5:]:
            raise SystemExit("charge %s diverged: %s" % (row[:5], got))
        passed += 1
    source = (HERE / "sigop_unit_charge.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn sigop_unit_charge(limit: u64, remaining: u64, sigops: u16, price: u64, count: u16) -> SigopUnitCharge",
        "if price != 0 && wide > UNIT_LIMIT / price",
        "charge = UNIT_LIMIT",
        "if remaining > limit",
        "if charge > remaining",
        "if summed < SIGOP_CAP",
        "priv const SIGOP_CAP: u64 = 65535",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("sigop_unit_charge.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("sigop_unit_charge.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    if "sign" in source:
        raise SystemExit("sigop_unit_charge.blood contains sign")
    if "\r" in source or "\r" in tests or "\r" in readme:
        raise SystemExit("package text contains CR")
    for token in (
        "sigop_unit_charge(250u64, 250u64, 0u16, 100u64, 2u16)",
        "fit_two.used == 200",
        "fit_two.sigops == 2u16",
        "sigop_unit_charge(250u64, 50u64, 2u16, 100u64, 1u16)",
        "over_one.used == 300",
        "sigop_unit_charge(0u64, 0u64, 65535u16, 0u64, 1u16)",
        "sigop_unit_charge(250u64, 250u64, 65534u16, 1u64, 2u16)",
        "capped.sigops == 65535u16",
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
    for pin in ("250", "300", "65535", "0"):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent sigop unit charge")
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
