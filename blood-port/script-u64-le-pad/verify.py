"""Independent oracle for little-endian u64 script operands.

A length above 8 is rejected. A shorter operand is padded with zero
high bytes. Python checks those pins with two decoders. No network.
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
    "bk-pad-vcenv.json",
    "bk-pad-vcenv-dump.py",
    "bk-pad-vcenv.cmd",
)


def by_shift(data):
    if len(data) > 8:
        return None
    value = 0
    for index, byte in enumerate(data):
        value |= byte << (8 * index)
    return value


def by_stdlib(data):
    if len(data) > 8:
        return None
    return int.from_bytes(bytes(data), "little")


def prove():
    passed = 0
    pins = (
        ((), 0),
        ((0,), 0),
        ((1,), 1),
        ((1, 0), 1),
        ((128,), 128),
        ((255,), 255),
        ((0, 1), 256),
        ((128, 0), 128),
        ((0, 0, 0, 0, 0, 0, 0, 128), 9223372036854775808),
        ((255, 255, 255, 255, 255, 255, 255, 255), 18446744073709551615),
        ((0, 0, 0, 0, 0, 0, 0, 0, 0), None),
        ((1, 0, 0, 0, 0, 0, 0, 0, 0), None),
    )
    for raw, expected in pins:
        data = list(raw)
        if by_shift(data) != expected or by_stdlib(data) != expected:
            raise SystemExit("pad diverged for %s" % (data,))
        passed += 1
    for value in range(256):
        if by_shift([value]) != value or by_stdlib([value]) != value:
            raise SystemExit("single byte diverged for %s" % value)
        if by_shift([value, 0]) != value or by_stdlib([0, value]) != (value << 8):
            raise SystemExit("two byte diverged for %s" % value)
        passed += 2
    source = (HERE / "pad.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn script_u64_le_padded(data: [u8]) -> Option<u64>",
        "if data.len() > 8",
        "return .None",
        "data[i].to_u64() << (i * 8)",
        "return .Some(out)",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("pad.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("pad.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    for banned in ("dstack", "secp", "sign", "finalized"):
        if banned in source:
            raise SystemExit("pad.blood contains %s" % banned)
    for token in (
        "script_u64_le_padded([]) == .Some(0u64)",
        "script_u64_le_padded([1u8]) == .Some(1u64)",
        "script_u64_le_padded([1u8, 0u8]) == .Some(1u64)",
        "script_u64_le_padded([128u8]) == .Some(128u64)",
        "script_u64_le_padded([0u8, 1u8]) == .Some(256u64)",
        "script_u64_le_padded([128u8, 0u8]) == .Some(128u64)",
        ".Some(9223372036854775808u64)",
        ".Some(18446744073709551615u64)",
        "script_u64_le_padded([0u8, 0u8, 0u8, 0u8, 0u8, 0u8, 0u8, 0u8, 0u8]) == .None",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    if "not a script engine" not in readme or "not a signer" not in readme:
        raise SystemExit("readme missing the scope limit")
    if "does not decide finality" not in readme:
        raise SystemExit("readme missing the finality limit")
    if "not a script-number decoder" not in readme:
        raise SystemExit("readme missing the decoder limit")
    if "current_adoption_allowed" not in readme or "live_sync_enabled" not in readme:
        raise SystemExit("readme missing the closed gates")
    for pin in ("0xb0", "0xb1", "128", "9223372036854775808"):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent script u64 pad")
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
