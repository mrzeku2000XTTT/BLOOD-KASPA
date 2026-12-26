"""Independent oracle for i32s_to_usizes.

A list becomes indexes only when every value is inside 0..=2147483647.
An empty list is an empty success. One value outside that bound rejects
the whole list. Python checks those pins. It does not execute a script.
No network.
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
    "bk-indexes-vcenv.json",
    "bk-indexes-vcenv-dump.py",
    "bk-indexes-vcenv.cmd",
)
I32_MAX = 2147483647
I64_MIN = -9223372036854775808
I64_MAX = 9223372036854775807


def indexes_from_i32(values):
    out = []
    for value in values:
        if value < 0 or value > I32_MAX:
            return None
        out.append(value)
    return out


def prove():
    passed = 0
    pins = (
        ([], []),
        ([0], [0]),
        ([1, 2], [1, 2]),
        ([I32_MAX], [I32_MAX]),
        ([-1], None),
        ([I32_MAX + 1], None),
        ([0, -1], None),
        ([-1, 0], None),
        ([1, I32_MAX + 1], None),
        ([I32_MAX, 0], [I32_MAX, 0]),
        ([I64_MIN], None),
        ([I64_MAX], None),
    )
    for values, expected in pins:
        got = indexes_from_i32(values)
        if got != expected:
            raise SystemExit("indexes diverged for %s" % (values,))
        if expected is None and got not in (None,):
            raise SystemExit("rejected list returned a prefix for %s" % (values,))
        passed += 1
    if indexes_from_i32([0, -1]) == [0]:
        raise SystemExit("returned a prefix of the successful values")
    if indexes_from_i32([1, I32_MAX + 1]) == [1]:
        raise SystemExit("returned a prefix before 2147483648")
    passed += 2
    for value in range(16):
        if indexes_from_i32([value, I32_MAX]) != [value, I32_MAX]:
            raise SystemExit("paired index diverged for %s" % value)
        passed += 1
    source = (HERE / "indexes.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn script_indexes_from_i32(values: [i64]) -> Option<Vec<u64>>",
        "value < 0i64",
        "value > 2147483647i64",
        "return .None",
        "out.push(std.i64.to_u64(value))",
        "return .Some(out)",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
        "i32s_to_usizes",
        "2607c4629fe3eddad4e957247c6955358fc96e04",
    ):
        if token not in source:
            raise SystemExit("indexes.blood missing %s" % token)
        passed += 1
    if source.count("//") != 1:
        raise SystemExit("indexes.blood comment count is not 1")
    passed += 1
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    passed += 1
    if "script_index_from_i32" in source or "script_index_from_i32" in tests:
        raise SystemExit("package calls script_index_from_i32")
    passed += 1
    for banned in ("dstack", "secp", "sign"):
        if banned in source or banned in tests:
            raise SystemExit("package contains %s" % banned)
        passed += 1
    for token in (
        "empty_out.len() == 0",
        "zero_out[0] == 0u64",
        "pair_out[0] == 1u64",
        "pair_out[1] == 2u64",
        "top_out[0] == 2147483647u64",
        "mixed_out[0] == 2147483647u64",
        "mixed_out[1] == 0u64",
        "script_indexes_from_i32(neg) == .None",
        "script_indexes_from_i32(over) == .None",
        "script_indexes_from_i32(after_zero) == .None",
        "script_indexes_from_i32(before_zero) == .None",
        "script_indexes_from_i32(after_one) == .None",
        "script_indexes_from_i32(lo) == .None",
        "script_indexes_from_i32(hi) == .None",
        "[0i64, -1i64]",
        "[-1i64, 0i64]",
        "[1i64, 2147483648i64]",
        "[2147483647i64, 0i64]",
        "[std.i64.MIN]",
        "[std.i64.MAX]",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
        passed += 1
    lines = readme.splitlines()
    if not any("not a script engine" in line and "not a signer" in line for line in lines):
        raise SystemExit("readme does not keep both limits on one line")
    passed += 1
    for token in (
        "i32s_to_usizes",
        "2607c4629fe3eddad4e957247c6955358fc96e04",
        "script_indexes_from_i32",
        "2147483647",
        "2147483648",
        "[0, -1]",
        "[-1, 0]",
        "[1, 2147483648]",
        "[2147483647, 0]",
        "current_adoption_allowed",
        "live_sync_enabled",
    ):
        if token not in readme:
            raise SystemExit("readme missing %s" % token)
        passed += 1
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    passed += 1
    print("PASS independent script indexes")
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
