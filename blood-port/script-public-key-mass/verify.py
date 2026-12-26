"""Independent oracle for script public key mass bytes.

Python checks the pinned 2-plus-length product. No network and no transaction
estimate.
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
    "bk-spkmass-vcenv.json",
    "bk-spkmass-vcenv-dump.py",
    "bk-spkmass-vcenv.cmd",
)

BYTE_LIMIT = 18446744073709551613
MASS_LIMIT = 18446744073709551615


def script_public_key_mass(script_len, mass_per_byte):
    if script_len > BYTE_LIMIT:
        return None
    bytes_ = 2 + script_len
    if mass_per_byte == 0:
        return 0
    if bytes_ > MASS_LIMIT // mass_per_byte:
        return None
    return bytes_ * mass_per_byte


def prove():
    passed = 0
    pins = (
        (0, 10, 20),
        (0, 0, 0),
        (34, 10, 360),
        (1, 1, 3),
        (BYTE_LIMIT, 1, MASS_LIMIT),
        (0, 9223372036854775807, 18446744073709551614),
    )
    for script_len, mass_per_byte, expected in pins:
        got = script_public_key_mass(script_len, mass_per_byte)
        if got != expected:
            raise SystemExit("script %s mass %s diverged: %s" % (script_len, mass_per_byte, got))
        passed += 1
    rejects = (
        (BYTE_LIMIT + 1, 1),
        (0, MASS_LIMIT),
        (1, 9223372036854775807),
    )
    for script_len, mass_per_byte in rejects:
        if script_public_key_mass(script_len, mass_per_byte) is not None:
            raise SystemExit("script %s mass %s was accepted" % (script_len, mass_per_byte))
        passed += 1
    if script_public_key_mass(0, 10) != 2 * 10:
        raise SystemExit("empty script skipped the version bytes")
    passed += 1
    source = (HERE / "script_public_key_mass.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn script_public_key_mass(script_len: u64, mass_per_byte: u64) -> Option<u64>",
        "if script_len > BYTE_LIMIT",
        "let bytes: u64 = VERSION_BYTES + script_len",
        "if mass_per_byte == 0",
        "return .Some(0)",
        "if bytes > MASS_LIMIT / mass_per_byte",
        "return .Some(bytes * mass_per_byte)",
        "priv const VERSION_BYTES: u64 = 2",
        "priv const BYTE_LIMIT: u64 = 18446744073709551613",
        "priv const MASS_LIMIT: u64 = 18446744073709551615",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("script_public_key_mass.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("script_public_key_mass.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    if "sign" in source:
        raise SystemExit("script_public_key_mass.blood contains sign")
    for banned in ("blake2b", "blake3", "std.hash", "std.crypto"):
        if banned in source:
            raise SystemExit("script_public_key_mass.blood contains %s" % banned)
    for token in (
        "script_public_key_mass(0, 10)",
        "empty == 20",
        "script_public_key_mass(0, 0)",
        "zero_mass == 0",
        "script_public_key_mass(34, 10)",
        "wide == 360",
        "script_public_key_mass(1, 1)",
        "one == 3",
        "script_public_key_mass(18446744073709551613, 1)",
        "top == 18446744073709551615",
        "script_public_key_mass(18446744073709551614, 1) == .None",
        "script_public_key_mass(0, 18446744073709551615) == .None",
        "script_public_key_mass(0, 9223372036854775807)",
        "half == 18446744073709551614",
        "script_public_key_mass(1, 9223372036854775807) == .None",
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
    for pin in ("20", "360", "18446744073709551613", "18446744073709551614", "9223372036854775807"):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    if "does not estimate a transaction" not in readme:
        raise SystemExit("readme missing the mass limit")
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent script public key mass")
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
