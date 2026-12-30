"""Independent oracle for transaction input and output estimated sizes.

Python checks the pinned lengths with integer addition. No network and no
full transaction estimate.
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
    "bk-txestparts-vcenv.json",
    "bk-txestparts-vcenv-dump.py",
    "bk-txestparts-vcenv.cmd",
)


def input_size(script_len, version):
    size = 36 + 8 + script_len + 8
    if version >= 1:
        size += 2
    return size


def output_size(script_len, has_covenant):
    size = 8 + 2 + 8 + script_len
    if has_covenant:
        size += 34
    return size


def prove():
    passed = 0
    input_pins = (
        (0, 0, 52),
        (1, 0, 53),
        (0, 1, 54),
        (3, 1, 57),
        (0, 65535, 54),
        (0, 2, 54),
        (3, 65535, 57),
        (100, 0, 152),
    )
    for script_len, version, expected in input_pins:
        got = input_size(script_len, version)
        if got != expected:
            raise SystemExit(
                "input script %s version %s diverged: %s" % (script_len, version, got)
            )
        if version == 0 and got != 36 + 8 + script_len + 8:
            raise SystemExit("version 0 added an extra field")
        if version >= 1 and got != 36 + 8 + script_len + 8 + 2:
            raise SystemExit("version %s did not add 2" % version)
        passed += 1
    output_pins = (
        (0, False, 18),
        (20, False, 38),
        (0, True, 52),
        (1, True, 53),
        (20, True, 72),
    )
    for script_len, has_covenant, expected in output_pins:
        got = output_size(script_len, has_covenant)
        if got != expected:
            raise SystemExit(
                "output script %s covenant %s diverged: %s"
                % (script_len, has_covenant, got)
            )
        base = 8 + 2 + 8 + script_len
        if has_covenant:
            if got != base + 34:
                raise SystemExit("covenant did not add 34")
        elif got != base:
            raise SystemExit("output without a covenant added extra bytes")
        passed += 1
    if input_size(0, 0) != 52 or output_size(0, False) != 18:
        raise SystemExit("empty parts diverged")
    passed += 1
    source = (HERE / "transaction_estimated_parts.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn transaction_input_estimated_size(script_len: u64, version: u16) -> u64",
        "pub fn transaction_output_estimated_size(script_len: u64, has_covenant: bool) -> u64",
        "let size: u64 = 36 + 8 + script_len + 8",
        "if version >= 1",
        "size = size + 2",
        "let size: u64 = 8 + 2 + 8 + script_len",
        "if has_covenant",
        "size = size + 34",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("transaction_estimated_parts.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("transaction_estimated_parts.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    if "sign" in source:
        raise SystemExit("transaction_estimated_parts.blood contains sign")
    for banned in (
        "blake2b",
        "blake3",
        "std.hash",
        "std.crypto",
        "transaction_estimated_serialized_size",
    ):
        if banned in source:
            raise SystemExit("transaction_estimated_parts.blood contains %s" % banned)
    for token in (
        "transaction_input_estimated_size(0, 0) == 52",
        "transaction_input_estimated_size(1, 0) == 53",
        "transaction_input_estimated_size(0, 1) == 54",
        "transaction_input_estimated_size(3, 1) == 57",
        "transaction_input_estimated_size(0, 65535) == 54",
        "transaction_output_estimated_size(0, false) == 18",
        "transaction_output_estimated_size(20, false) == 38",
        "transaction_output_estimated_size(0, true) == 52",
        "transaction_output_estimated_size(1, true) == 53",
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
    for pin in ("52", "53", "54", "57", "18", "38", "65535"):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    if "not the full transaction estimate" not in readme:
        raise SystemExit("readme missing the estimate limit")
    if "count byte" not in readme:
        raise SystemExit("readme missing the version 0 count-byte limit")
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent transaction estimated parts")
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
