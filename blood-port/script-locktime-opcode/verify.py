"""Independent oracle for CLTV and CSV opcode results.

CLTV checks type, then stack greater than the transaction, then max
sequence. CSV treats a disabled stack operand as success before any
input check. Python checks those pins. No network.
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
    "bk-lock-vcenv.json",
    "bk-lock-vcenv-dump.py",
    "bk-lock-vcenv.cmd",
)
THRESHOLD = 500000000000
DISABLED = 1 << 63
MASK = 0xFFFFFFFF
U64_MAX = (1 << 64) - 1


def cltv(tx_lock, stack_lock, input_sequence):
    tx_time = tx_lock < THRESHOLD
    stack_time = stack_lock < THRESHOLD
    if tx_time != stack_time:
        return 1
    if stack_lock > tx_lock:
        return 2
    if input_sequence == U64_MAX:
        return 3
    return 0


def csv(stack_sequence, input_sequence):
    if stack_sequence & DISABLED:
        return 0
    if input_sequence & DISABLED:
        return 1
    if (stack_sequence & MASK) > (input_sequence & MASK):
        return 2
    return 0


def prove():
    passed = 0
    cltv_pins = (
        (0, 0, 0, 0),
        (10, 10, 0, 0),
        (10, 9, 0, 0),
        (0, 1, 0, 2),
        (THRESHOLD - 1, THRESHOLD, 0, 1),
        (THRESHOLD, THRESHOLD - 1, 0, 1),
        (THRESHOLD, THRESHOLD, 0, 0),
        (THRESHOLD, THRESHOLD + 1, 0, 2),
        (10, 10, U64_MAX, 3),
        (10, 11, U64_MAX, 2),
        (1, THRESHOLD, U64_MAX, 1),
    )
    csv_pins = (
        (0, 0, 0),
        (5, 5, 0),
        (6, 5, 2),
        (DISABLED, 0, 0),
        (DISABLED | 100, DISABLED, 0),
        (1, DISABLED, 1),
        (1, DISABLED | 5, 1),
        (MASK, MASK, 0),
        (0, MASK, 0),
        (1 << 32, 0, 0),
        ((1 << 32) | 1, 0, 2),
    )
    for tx_lock, stack_lock, sequence, expected in cltv_pins:
        if cltv(tx_lock, stack_lock, sequence) != expected:
            raise SystemExit("cltv diverged for %s %s %s" % (tx_lock, stack_lock, sequence))
        passed += 1
    for stack_sequence, input_sequence, expected in csv_pins:
        if csv(stack_sequence, input_sequence) != expected:
            raise SystemExit("csv diverged for %s %s" % (stack_sequence, input_sequence))
        passed += 1
    source = (HERE / "lock.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn script_cltv_status(tx_lock: u64, stack_lock: u64, input_sequence: u64) -> u8",
        "if tx_time != stack_time",
        "if stack_lock > tx_lock",
        "if input_sequence == std.u64.MAX",
        "pub fn script_csv_status(stack_sequence: u64, input_sequence: u64) -> u8",
        "stack_sequence & SEQUENCE_LOCK_TIME_DISABLED",
        "input_sequence & SEQUENCE_LOCK_TIME_DISABLED",
        "SEQUENCE_LOCK_TIME_MASK",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("lock.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("lock.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    for banned in ("dstack", "secp", "sign", "header_daa", "median"):
        if banned in source:
            raise SystemExit("lock.blood contains %s" % banned)
    for token in (
        "script_cltv_status(0, 0, 0) == 0",
        "script_cltv_status(0, 1, 0) == 2",
        "script_cltv_status(499999999999, 500000000000, 0) == 1",
        "script_cltv_status(500000000000, 500000000001, 0) == 2",
        "script_cltv_status(10, 10, std.u64.MAX) == 3",
        "script_cltv_status(10, 11, std.u64.MAX) == 2",
        "script_cltv_status(1, 500000000000, std.u64.MAX) == 1",
        "script_csv_status(9223372036854775808, 0) == 0",
        "script_csv_status(1, 9223372036854775808) == 1",
        "script_csv_status(6, 5) == 2",
        "script_csv_status(4294967296, 0) == 0",
        "script_csv_status(4294967297, 0) == 2",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    if "not a script engine" not in readme or "not a signer" not in readme:
        raise SystemExit("readme missing the scope limit")
    if "does not decide header finality" not in readme:
        raise SystemExit("readme missing the finality limit")
    if "current_adoption_allowed" not in readme or "live_sync_enabled" not in readme:
        raise SystemExit("readme missing the closed gates")
    for pin in ("0xb0", "0xb1", "500000000000", "4294967295", "9223372036854775808"):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent script locktime opcode")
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
