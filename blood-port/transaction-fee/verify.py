"""Independent oracle for the populated transaction fee.

Python checks the pinned input total minus the output total. No network.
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
    "bk-txfee-vcenv.json",
    "bk-txfee-vcenv-dump.py",
    "bk-txfee-vcenv.cmd",
)

MAX_SOMPI = 2900000000000000000
AMOUNT_LIMIT = 18446744073709551615


def add_amounts(values):
    total = 0
    for value in values:
        if total > AMOUNT_LIMIT - value:
            return None
        total += value
    return total


def transaction_fee(input_amounts, output_values):
    total_in = add_amounts(input_amounts)
    if total_in is None or total_in > MAX_SOMPI:
        return None
    total_out = add_amounts(output_values)
    if total_out is None or total_out > total_in:
        return None
    return total_in - total_out


def prove():
    passed = 0
    pins = (
        ((), (), 0),
        ((100,), (40,), 60),
        ((100, 50), (30, 20), 100),
        ((40,), (40,), 0),
        ((MAX_SOMPI,), (0,), MAX_SOMPI),
        ((MAX_SOMPI,), (1,), MAX_SOMPI - 1),
        ((5, 5), (3, 3), 4),
    )
    for inputs, outputs, expected in pins:
        got = transaction_fee(inputs, outputs)
        if got != expected:
            raise SystemExit("fee %s %s diverged" % (inputs, outputs))
        passed += 1
    rejects = (
        ((40,), (41,)),
        ((MAX_SOMPI + 1,), (0,)),
        ((MAX_SOMPI, 1), (0,)),
        ((10,), (10, 1)),
        ((MAX_SOMPI,), (AMOUNT_LIMIT, 1)),
    )
    for inputs, outputs in rejects:
        if transaction_fee(inputs, outputs) is not None:
            raise SystemExit("fee %s %s was accepted" % (inputs, outputs))
        passed += 1
    source = (HERE / "transaction_fee.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn transaction_fee(input_amounts: [u64], output_values: [u64]) -> Option<u64>",
        "if total_in > MAX_SOMPI",
        "if total_out > total_in",
        "return .Some(total_in - total_out)",
        "priv const MAX_SOMPI: u64 = 2900000000000000000",
        "if total > AMOUNT_LIMIT - value",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("transaction_fee.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("transaction_fee.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    if "sign" in source:
        raise SystemExit("transaction_fee.blood contains sign")
    for token in (
        "let empty: [u64] = []",
        "transaction_fee(empty, empty)",
        "zero == 0",
        "transaction_fee([100u64], [40u64])",
        "simple == 60",
        "transaction_fee([100u64, 50], [30u64, 20])",
        "split == 100",
        "transaction_fee([40u64], [40u64])",
        "exact == 0",
        "transaction_fee([2900000000000000000u64], [0u64])",
        "full == 2900000000000000000",
        "transaction_fee([2900000000000000000u64], [1u64])",
        "rest == 2899999999999999999",
        "transaction_fee([40u64], [41u64]) == .None",
        "transaction_fee([2900000000000000001u64], [0u64]) == .None",
        "transaction_fee([2900000000000000000u64, 1], [0u64]) == .None",
        "transaction_fee([10u64], [10u64, 1]) == .None",
        "transaction_fee([2900000000000000000u64], [18446744073709551615u64, 1]) == .None",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    scope = "not a script engine and not a signer"
    if not any(scope in line for line in readme.splitlines()):
        raise SystemExit("readme scope limit is not one line")
    if "does not check a script" not in readme:
        raise SystemExit("readme missing the script limit")
    for pin in ("60", "2900000000000000000", "2899999999999999999"):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent transaction fee")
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
