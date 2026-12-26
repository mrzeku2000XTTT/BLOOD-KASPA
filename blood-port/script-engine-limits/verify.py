"""Independent oracle for the public txscript engine limits.

Python checks the nine pinned numbers from crypto/txscript/src/lib.rs at
2607c4629fe3eddad4e957247c6955358fc96e04. sequence_lock_time_disabled is
1 << 63. sequence_lock_time_mask is 0x00000000ffffffff. The Rust multisig
constant is misspelled MAX_PUB_KEYS_PER_MUTLTISIG and the value is 20.
No script engine and no finality decision. No network.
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
    "bk-scriptlimits-vcenv.json",
    "bk-scriptlimits-vcenv-dump.py",
    "bk-scriptlimits-vcenv.cmd",
)

PINS = (
    ("max_script_public_key_version", 0),
    ("max_stack_size", 244),
    ("max_scripts_size", 1000000),
    ("max_script_element_size", 1000000),
    ("max_ops_per_script", 1000000),
    ("sequence_lock_time_disabled", 1 << 63),
    ("sequence_lock_time_mask", 0x00000000FFFFFFFF),
    ("lock_time_threshold", 500000000000),
    ("max_pub_keys_per_multisig", 20),
)


def prove():
    passed = 0
    expected = dict(PINS)
    if expected["sequence_lock_time_disabled"] != 9223372036854775808:
        raise SystemExit("disabled bit is not 1 << 63")
    if expected["sequence_lock_time_mask"] != 4294967295:
        raise SystemExit("sequence mask is not the low 32 bits")
    if expected["lock_time_threshold"] != 500000000000:
        raise SystemExit("lock time threshold diverged")
    passed += 3
    if len(expected) != 9:
        raise SystemExit("expected nine limits")
    for name, value in PINS:
        if expected[name] != value:
            raise SystemExit("pin diverged for %s" % name)
        passed += 1
    if expected["sequence_lock_time_disabled"] == expected["sequence_lock_time_mask"]:
        raise SystemExit("disabled bit collapsed to the mask")
    if expected["sequence_lock_time_disabled"] == expected["lock_time_threshold"]:
        raise SystemExit("disabled bit collapsed to the threshold")
    if expected["max_stack_size"] == expected["max_scripts_size"]:
        raise SystemExit("stack cap collapsed to the script cap")
    if expected["max_pub_keys_per_multisig"] == expected["max_script_public_key_version"]:
        raise SystemExit("multisig cap collapsed to the version")
    if expected["max_scripts_size"] != expected["max_script_element_size"]:
        raise SystemExit("script and element caps diverged")
    if expected["max_scripts_size"] != expected["max_ops_per_script"]:
        raise SystemExit("script and op caps diverged")
    passed += 6
    source = (HERE / "limits.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for name, value in PINS:
        signature = "pub fn %s() -> u64" % name
        if signature not in source:
            raise SystemExit("limits.blood missing %s" % signature)
        if name == "sequence_lock_time_disabled":
            literal = "return 9223372036854775808u64"
        else:
            literal = "return %s" % value
        if literal not in source:
            raise SystemExit("limits.blood missing %s" % literal)
        passed += 1
    for token in (
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
        "MAX_PUB_KEYS_PER_MUTLTISIG",
        "MAX_STACK_SIZE",
        "SEQUENCE_LOCK_TIME_DISABLED",
        "LOCK_TIME_THRESHOLD",
    ):
        if token not in source:
            raise SystemExit("limits.blood missing %s" % token)
        passed += 1
    if source.count("//") != 1:
        raise SystemExit("limits.blood comment count is not 1")
    passed += 1
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    passed += 1
    if "fn max_pub_keys_per_mutltisig" in source:
        raise SystemExit("Blood function copied the Rust misspelling")
    passed += 1
    for banned in ("TxScriptEngine", "execute_opcode", "is_final", "check_lock_time"):
        if banned in source or banned in tests:
            raise SystemExit("package decides execution or finality via %s" % banned)
    passed += 1
    for token in (
        "max_script_public_key_version() == 0",
        "max_stack_size() == 244",
        "max_scripts_size() == 1000000",
        "max_script_element_size() == 1000000",
        "max_ops_per_script() == 1000000",
        "sequence_lock_time_disabled() == 9223372036854775808u64",
        "sequence_lock_time_mask() == 4294967295",
        "lock_time_threshold() == 500000000000",
        "max_pub_keys_per_multisig() == 20",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
        "sequence_lock_time_disabled() != sequence_lock_time_mask()",
        "sequence_lock_time_disabled() != lock_time_threshold()",
        "max_stack_size() != max_scripts_size()",
        "max_pub_keys_per_multisig() != max_script_public_key_version()",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
        passed += 1
    if "not a script engine" not in readme or "does not decide finality" not in readme:
        raise SystemExit("readme missing the scope limit")
    if "MAX_PUB_KEYS_PER_MUTLTISIG" not in readme:
        raise SystemExit("readme missing the Rust misspelling")
    if "current_adoption_allowed" not in readme or "live_sync_enabled" not in readme:
        raise SystemExit("readme missing the closed gates")
    passed += 3
    for pin in (
        "0",
        "244",
        "1000000",
        "9223372036854775808",
        "4294967295",
        "500000000000",
        "20",
        "1 << 63",
    ):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
        passed += 1
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    passed += 1
    print("PASS independent script engine limits")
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
