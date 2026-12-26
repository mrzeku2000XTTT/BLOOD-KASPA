"""Independent oracle for ScriptBuilder::explicit_push_encoded_size.

Python checks the same additions as explicit_push_size. Length 0 through
75 is length + 1. Length 76 through 255 is length + 2. Length 256 through
65535 is length + 3. A longer length is length + 5. Length 1 is 2. The
canonical encoding of the byte 0x01 is one byte, and this oracle does not
use that form. It does not build the push bytes. No network.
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
    "bk-explicitpush-vcenv.json",
    "bk-explicitpush-vcenv-dump.py",
    "bk-explicitpush-vcenv.cmd",
)


def explicit_push_size(data_len):
    if data_len <= 75:
        return data_len + 1
    if data_len <= 255:
        return data_len + 2
    if data_len <= 65535:
        return data_len + 3
    return data_len + 5


def expect(data_len, encoded):
    got = explicit_push_size(data_len)
    if got != encoded:
        raise SystemExit("explicit push size diverged for %s: %s" % (data_len, got))


def prove():
    passed = 0
    pins = (
        (0, 1),
        (1, 2),
        (75, 76),
        (76, 78),
        (255, 257),
        (256, 259),
        (65535, 65538),
        (65536, 65541),
        (74, 75),
        (254, 256),
        (257, 260),
        (65534, 65537),
        (65537, 65542),
        (3000001, 3000006),
    )
    for data_len, encoded in pins:
        expect(data_len, encoded)
        passed += 1
    if explicit_push_size(1) == 1:
        raise SystemExit("length 1 used the one-byte canonical form")
    passed += 1
    source = (HERE / "size.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn explicit_push_size(data_len: u64) -> u64",
        "data_len <= 75",
        "return data_len + 1",
        "data_len <= 255",
        "return data_len + 2",
        "data_len <= 65535",
        "return data_len + 3",
        "return data_len + 5",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("size.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("size.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    for banned in ("Vec<u8>", ".push(", "OpData", "OpPushData"):
        if banned in source or banned in tests:
            raise SystemExit("package builds push bytes via %s" % banned)
    for token in (
        "explicit_push_size(0) == 1",
        "explicit_push_size(1) == 2",
        "explicit_push_size(1) != 1",
        "explicit_push_size(75) == 76",
        "explicit_push_size(76) == 78",
        "explicit_push_size(255) == 257",
        "explicit_push_size(256) == 259",
        "explicit_push_size(65535) == 65538",
        "explicit_push_size(65536) == 65541",
        "explicit_push_size(3000001) == 3000006",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    if "not a script engine" not in readme or "not a signer" not in readme:
        raise SystemExit("readme missing the scope limit")
    if "does not build the push bytes" not in readme:
        raise SystemExit("readme missing the size-only note")
    if "Op1Negate" not in readme or "Op1 through Op16" not in readme:
        raise SystemExit("readme missing the non-canonical note")
    if "Length 1 returns 2" not in readme or "one byte" not in readme:
        raise SystemExit("readme missing the length-1 distinction")
    if "current_adoption_allowed" not in readme or "live_sync_enabled" not in readme:
        raise SystemExit("readme missing the closed gates")
    for pin in ("0 is 1", "1 is 2", "75 is 76", "76 is 78", "255 is 257", "256 is 259", "65535 is 65538", "65536 is 65541"):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent explicit push size")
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
