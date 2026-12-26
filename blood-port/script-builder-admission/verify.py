"""Independent oracle for ScriptBuilder admission.

Python checks add_op, add_ops, and validate_data_push from
crypto/txscript/src/script_builder.rs at
2607c4629fe3eddad4e957247c6955358fc96e04. MAX_SCRIPTS_SIZE and
MAX_SCRIPT_ELEMENT_SIZE are both 1000000. Additions do not wrap. No
script bytes are built. No network.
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
    "bk-sbadmit-vcenv.json",
    "bk-sbadmit-vcenv-dump.py",
    "bk-sbadmit-vcenv.cmd",
)

CAP = 1000000
U64_MAX = 18446744073709551615
OPCODE_PINS = (
    (0, True),
    (999999, True),
    (1000000, False),
    (1000001, False),
    (U64_MAX, False),
)
OPCODES_PINS = (
    (0, 0, True),
    (999999, 1, True),
    (1000000, 0, True),
    (1000000, 1, False),
    (999998, 2, True),
    (999999, 2, False),
    (U64_MAX, 1, False),
)
DATA_PINS = (
    (0, 1, 0, True),
    (999999, 1, 0, True),
    (1000000, 1, 0, False),
    (0, 1000000, 999995, True),
    (1, 1000000, 0, False),
    (0, 1, 1000000, True),
    (0, 1, 1000001, False),
    (0, 1000006, 1000001, False),
    (U64_MAX, 1, 0, False),
)


def opcode_append_fits(script_len):
    return script_len < CAP


def opcodes_append_fits(script_len, extra):
    if extra > U64_MAX - script_len:
        return False
    return (script_len + extra) <= CAP


def data_append_fits(script_len, encoded_size, payload_len):
    if encoded_size > U64_MAX - script_len:
        return False
    if (script_len + encoded_size) > CAP:
        return False
    if payload_len > CAP:
        return False
    return True


def wrapping_sum(left, right):
    return (left + right) & U64_MAX


def prove():
    passed = 0
    if CAP != 1000000:
        raise SystemExit("script and element caps are not 1000000")
    passed += 1
    for script_len, expected in OPCODE_PINS:
        if opcode_append_fits(script_len) != expected:
            raise SystemExit("opcode pin diverged for %s" % script_len)
        passed += 1
    for script_len, extra, expected in OPCODES_PINS:
        if opcodes_append_fits(script_len, extra) != expected:
            raise SystemExit("opcodes pin diverged for %s %s" % (script_len, extra))
        passed += 1
    for script_len, encoded_size, payload_len, expected in DATA_PINS:
        if data_append_fits(script_len, encoded_size, payload_len) != expected:
            raise SystemExit(
                "data pin diverged for %s %s %s" % (script_len, encoded_size, payload_len)
            )
        passed += 1
    if wrapping_sum(U64_MAX, 1) != 0:
        raise SystemExit("wrapping u64 max plus one is not 0")
    if wrapping_sum(U64_MAX, 1) <= CAP and not opcodes_append_fits(U64_MAX, 1):
        passed += 1
    else:
        raise SystemExit("opcodes append wrapped u64 max")
    if data_append_fits(U64_MAX, 1, 0):
        raise SystemExit("data append wrapped u64 max")
    passed += 1
    if opcodes_append_fits(1000000, 0) is not True:
        raise SystemExit("zero extra opcodes do not fit on a full script")
    if opcode_append_fits(1000000):
        raise SystemExit("one opcode fits on a full script")
    passed += 2
    if not data_append_fits(0, 1, CAP):
        raise SystemExit("payload length 1000000 does not fit the element cap")
    if data_append_fits(0, CAP + 6, CAP + 1):
        raise SystemExit("oversized encoded push fit")
    passed += 2
    source = (HERE / "admission.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for signature in (
        "pub fn opcode_append_fits(script_len: u64) -> bool",
        "pub fn opcodes_append_fits(script_len: u64, extra: u64) -> bool",
        "pub fn data_append_fits(script_len: u64, encoded_size: u64, payload_len: u64) -> bool",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if signature not in source:
            raise SystemExit("admission.blood missing %s" % signature)
        passed += 1
    op_body = source.split("pub fn opcode_append_fits", 1)[1].split("pub fn opcodes_append_fits", 1)[0]
    ops_body = source.split("pub fn opcodes_append_fits", 1)[1].split("pub fn data_append_fits", 1)[0]
    data_body = source.split("pub fn data_append_fits", 1)[1]
    if "+" in op_body:
        raise SystemExit("opcode_append_fits adds instead of comparing script_len")
    if "script_len < 1000000u64" not in op_body:
        raise SystemExit("opcode_append_fits is not script_len < 1000000")
    passed += 2
    ops_guard = "extra > (18446744073709551615u64 - script_len)"
    ops_add = "let sum = script_len + extra"
    if ops_guard not in ops_body or ops_add not in ops_body:
        raise SystemExit("opcodes_append_fits missing the overflow guard")
    if ops_body.find(ops_guard) > ops_body.find(ops_add):
        raise SystemExit("opcodes_append_fits adds before the overflow guard")
    if "sum <= 1000000u64" not in ops_body:
        raise SystemExit("opcodes_append_fits does not accept a sum of 1000000")
    passed += 3
    data_guard = "encoded_size > (18446744073709551615u64 - script_len)"
    data_add = "let sum = script_len + encoded_size"
    data_budget = "if sum > 1000000u64"
    data_payload = "if payload_len > 1000000u64"
    if data_guard not in data_body or data_add not in data_body:
        raise SystemExit("data_append_fits missing the script-budget overflow guard")
    if data_body.find(data_guard) > data_body.find(data_add):
        raise SystemExit("data_append_fits adds before the overflow guard")
    if data_budget not in data_body or data_payload not in data_body:
        raise SystemExit("data_append_fits missing budget or element checks")
    if data_body.find(data_add) > data_body.find(data_budget):
        raise SystemExit("data_append_fits checks the budget before the sum exists")
    if data_body.find(data_budget) > data_body.find(data_payload):
        raise SystemExit("data_append_fits checks the element cap before the script budget")
    passed += 4
    if source.count("//") != 1:
        raise SystemExit("admission.blood comment count is not 1")
    passed += 1
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    passed += 1
    for token in (
        "crypto/txscript/src/script_builder.rs",
        "2607c4629fe3eddad4e957247c6955358fc96e04",
        "MAX_SCRIPTS_SIZE",
        "MAX_SCRIPT_ELEMENT_SIZE",
        "both 1000000",
        "opcode_append_fits is add_op",
        "opcodes_append_fits is the add_ops check",
        "data_append_fits is validate_data_push",
        "Adding zero opcodes fits even when script_len is 1000000",
        "Payload length 1000000 fits the element cap",
        "Do not wrap the additions",
        "Do not build script bytes",
    ):
        if token not in source:
            raise SystemExit("admission.blood missing %s" % token)
        passed += 1
    for banned in (
        "let mut",
        "ScriptBuilder::new",
        ".push",
        "drain(",
        "fn add_op",
        "fn add_ops",
        "fn add_data",
        "Vec<",
    ):
        if banned in source or banned in tests:
            raise SystemExit("package builds script bytes via %s" % banned)
        passed += 1
    for token in (
        "opcode_append_fits(0) == true",
        "opcode_append_fits(999999) == true",
        "opcode_append_fits(1000000) == false",
        "opcode_append_fits(1000001) == false",
        "opcode_append_fits(18446744073709551615u64) == false",
        "opcodes_append_fits(0, 0) == true",
        "opcodes_append_fits(999999, 1) == true",
        "opcodes_append_fits(1000000, 0) == true",
        "opcodes_append_fits(1000000, 1) == false",
        "opcodes_append_fits(999998, 2) == true",
        "opcodes_append_fits(999999, 2) == false",
        "opcodes_append_fits(18446744073709551615u64, 1) == false",
        "data_append_fits(0, 1, 0) == true",
        "data_append_fits(999999, 1, 0) == true",
        "data_append_fits(1000000, 1, 0) == false",
        "data_append_fits(0, 1000000, 999995) == true",
        "data_append_fits(1, 1000000, 0) == false",
        "data_append_fits(0, 1, 1000000) == true",
        "data_append_fits(0, 1, 1000001) == false",
        "data_append_fits(0, 1000006, 1000001) == false",
        "data_append_fits(18446744073709551615u64, 1, 0) == false",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
        passed += 1
    for token in (
        "script_builder.rs",
        "2607c4629fe3eddad4e957247c6955358fc96e04",
        "MAX_SCRIPTS_SIZE",
        "MAX_SCRIPT_ELEMENT_SIZE",
        "1000000",
        "add_op",
        "add_ops",
        "validate_data_push",
        "does not build script bytes",
        "current_adoption_allowed",
        "live_sync_enabled",
        "opcode_append_fits(0)",
        "opcode_append_fits(999999)",
        "opcode_append_fits(1000000)",
        "opcode_append_fits(1000001)",
        "opcodes_append_fits(0, 0)",
        "opcodes_append_fits(999999, 1)",
        "opcodes_append_fits(1000000, 0)",
        "opcodes_append_fits(1000000, 1)",
        "opcodes_append_fits(999998, 2)",
        "opcodes_append_fits(999999, 2)",
        "opcodes_append_fits(18446744073709551615, 1)",
        "data_append_fits(0, 1, 0)",
        "data_append_fits(999999, 1, 0)",
        "data_append_fits(1000000, 1, 0)",
        "data_append_fits(0, 1000000, 999995)",
        "data_append_fits(1, 1000000, 0)",
        "data_append_fits(0, 1, 1000000)",
        "data_append_fits(0, 1, 1000001)",
        "data_append_fits(0, 1000006, 1000001)",
        "data_append_fits(18446744073709551615, 1, 0)",
    ):
        if token not in readme:
            raise SystemExit("readme missing %s" % token)
        passed += 1
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    passed += 1
    print("PASS independent script builder admission")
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
