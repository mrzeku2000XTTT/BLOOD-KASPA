"""Independent oracle for OpCodeMetadata classification.

Python checks the pinned opcode classes. no_cost_opcode is 0x60.
is_push_opcode is code <= 0x60. is_disabled is 0x80, 0x81, 0x8d, 0x8e,
0x98, and 0x99. always_illegal is 0x65 and 0x66. is_conditional is 0x63
through 0x68. OpVer 0x62 is not always illegal. OpReserved 0x50 is a
push. The functions classify the opcode byte only. No network.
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
    "bk-opcodeclass-vcenv.json",
    "bk-opcodeclass-vcenv-dump.py",
    "bk-opcodeclass-vcenv.cmd",
)

DISABLED = (0x80, 0x81, 0x8D, 0x8E, 0x98, 0x99)
ILLEGAL = (0x65, 0x66)


def classify(code):
    push = code <= 0x60
    disabled = code in DISABLED
    illegal = code in ILLEGAL
    conditional = 0x63 <= code <= 0x68
    return (push, disabled, illegal, conditional)


def prove():
    passed = 0
    if 0x60 != 96:
        raise SystemExit("no cost opcode is not 96")
    passed += 1
    pins = (
        (0x00, (True, False, False, False)),
        (0x4F, (True, False, False, False)),
        (0x50, (True, False, False, False)),
        (0x51, (True, False, False, False)),
        (0x60, (True, False, False, False)),
        (0x61, (False, False, False, False)),
        (0x62, (False, False, False, False)),
        (0x63, (False, False, False, True)),
        (0x64, (False, False, False, True)),
        (0x65, (False, False, True, True)),
        (0x66, (False, False, True, True)),
        (0x67, (False, False, False, True)),
        (0x68, (False, False, False, True)),
        (0x69, (False, False, False, False)),
        (0x6A, (False, False, False, False)),
        (0x7F, (False, False, False, False)),
        (0x80, (False, True, False, False)),
        (0x81, (False, True, False, False)),
        (0x82, (False, False, False, False)),
        (0x8C, (False, False, False, False)),
        (0x8D, (False, True, False, False)),
        (0x8E, (False, True, False, False)),
        (0x8F, (False, False, False, False)),
        (0x97, (False, False, False, False)),
        (0x98, (False, True, False, False)),
        (0x99, (False, True, False, False)),
        (0x9A, (False, False, False, False)),
        (0x89, (False, False, False, False)),
        (0xFF, (False, False, False, False)),
    )
    for code, expected in pins:
        got = classify(code)
        if got != expected:
            raise SystemExit("opcode class diverged for %02x: %s" % (code, got))
        passed += 1
    source = (HERE / "class.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn no_cost_opcode() -> u8",
        "return 0x60",
        "pub fn is_push_opcode(code: u8) -> bool",
        "code <= no_cost_opcode()",
        "pub fn is_disabled(code: u8) -> bool",
        "code == 0x80",
        "code == 0x81",
        "code == 0x8d",
        "code == 0x8e",
        "code == 0x98",
        "code == 0x99",
        "pub fn always_illegal(code: u8) -> bool",
        "code == 0x65",
        "code == 0x66",
        "pub fn is_conditional(code: u8) -> bool",
        "code >= 0x63 && code <= 0x68",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("class.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("class.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    for banned in ("execute", "signature", "secp"):
        if banned in source:
            raise SystemExit("class.blood contains %s" % banned)
    for token in (
        "no_cost_opcode() == 0x60",
        "is_push_opcode(0x00) == true",
        "is_push_opcode(0x50) == true",
        "is_push_opcode(0x60) == true",
        "is_push_opcode(0x61) == false",
        "always_illegal(0x62) == false",
        "is_conditional(0x63) == true",
        "always_illegal(0x65) == true",
        "is_conditional(0x65) == true",
        "is_conditional(0x68) == true",
        "is_conditional(0x69) == false",
        "is_disabled(0x80) == true",
        "is_disabled(0x81) == true",
        "is_push_opcode(0x80) == false",
        "is_disabled(0x8d) == true",
        "is_disabled(0x8e) == true",
        "is_disabled(0x98) == true",
        "is_disabled(0x99) == true",
        "is_disabled(0x82) == false",
        "always_illegal(0x89) == false",
        "class_ok(255) == true",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    if "not a script engine" not in readme or "not a signer" not in readme:
        raise SystemExit("readme missing the scope limit")
    if "opcode byte only" not in readme:
        raise SystemExit("readme missing the opcode-byte note")
    if "current_adoption_allowed" not in readme or "live_sync_enabled" not in readme:
        raise SystemExit("readme missing the closed gates")
    for pin in (
        "0x00` is push",
        "0x50` is push",
        "0x60` is",
        "0x61` is not push",
        "0x62` is not always illegal",
        "0x63` through",
        "0x68` are conditional",
        "0x65` and `0x66` are always illegal",
        "0x69` is",
        "0x80`, `0x81`, `0x8d`, `0x8e`, `0x98`, and `0x99` are",
    ):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent opcode class")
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
