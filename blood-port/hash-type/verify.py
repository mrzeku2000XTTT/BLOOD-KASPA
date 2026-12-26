"""Independent oracle for the hash-type byte.

The allow list is six bytes. Predicates use the mask and accept bytes
outside that list. Python checks the pinned results. No network.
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
    "bk-htype-vcenv.json",
    "bk-htype-vcenv-dump.py",
    "bk-htype-vcenv.cmd",
)
ALLOWED = (0x01, 0x02, 0x04, 0x81, 0x82, 0x84)


def from_u8(value):
    if value in ALLOWED:
        return value
    return None


def is_all(value):
    return (value & 0x07) == 0x01


def is_none(value):
    return (value & 0x07) == 0x02


def is_single(value):
    return (value & 0x07) == 0x04


def is_anyone(value):
    return (value & 0x80) == 0x80


def prove():
    passed = 0
    for value in range(256):
        allowed = from_u8(value)
        if value in ALLOWED and allowed != value:
            raise SystemExit("allow list missed %s" % value)
        if value not in ALLOWED and allowed is not None:
            raise SystemExit("allow list accepted %s" % value)
        passed += 1
    pins = (
        (0x01, True, False, False, False),
        (0x02, False, True, False, False),
        (0x04, False, False, True, False),
        (0x81, True, False, False, True),
        (0x82, False, True, False, True),
        (0x84, False, False, True, True),
        (0x09, True, False, False, False),
        (0x0A, False, True, False, False),
        (0x0C, False, False, True, False),
        (0x80, False, False, False, True),
        (0x00, False, False, False, False),
        (0x03, False, False, False, False),
        (0xFF, False, False, False, True),
    )
    for value, want_all, want_none, want_single, want_anyone in pins:
        if is_all(value) != want_all or is_none(value) != want_none or is_single(value) != want_single or is_anyone(value) != want_anyone:
            raise SystemExit("predicate diverged for %s" % value)
        passed += 1
    if from_u8(0x09) is not None or from_u8(0x80) is not None:
        raise SystemExit("mask-only bytes were allowed")
    passed += 1
    source = (HERE / "hash_type.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn hash_type_from_u8(value: u8) -> Option<u8>",
        "pub fn hash_type_is_all(value: u8) -> bool",
        "pub fn hash_type_is_none(value: u8) -> bool",
        "pub fn hash_type_is_single(value: u8) -> bool",
        "pub fn hash_type_is_anyone(value: u8) -> bool",
        "(value & 7u8) == 1u8",
        "(value & 7u8) == 2u8",
        "(value & 7u8) == 4u8",
        "(value & 0x80u8) == 0x80u8",
        "value == 0x81u8",
        "value == 0x82u8",
        "value == 0x84u8",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("hash_type.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("hash_type.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    for banned in ("dstack", "secp", "sign"):
        if banned in source:
            raise SystemExit("hash_type.blood contains %s" % banned)
    for token in (
        "hash_type_from_u8(0x01) == .Some(0x01)",
        "hash_type_from_u8(0x84) == .Some(0x84)",
        "hash_type_from_u8(0x80) == .None",
        "hash_type_from_u8(0x09) == .None",
        "hash_type_is_all(0x09) == true",
        "hash_type_is_none(0x0a) == true",
        "hash_type_is_single(0x0c) == true",
        "hash_type_is_anyone(0x80) == true",
        "hash_type_is_anyone(0x01) == false",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    if "not a script engine" not in readme or "not a signer" not in readme:
        raise SystemExit("readme missing the scope limit")
    if "current_adoption_allowed" not in readme or "live_sync_enabled" not in readme:
        raise SystemExit("readme missing the closed gates")
    for pin in ("0x01", "0x02", "0x04", "0x81", "0x82", "0x84", "0x07", "0x80"):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent hash type")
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
