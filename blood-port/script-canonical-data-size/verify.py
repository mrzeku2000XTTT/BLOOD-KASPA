"""Independent oracle for ScriptBuilder::canonical_data_size.

Python checks the same sizes as canonical_data_size. Empty data is 1.
A single byte from 1 through 16 is 1. A single byte 0x81 is 1. Every
other payload uses the explicit size. Length 0 through 75 would add 1,
but empty is already handled. A single byte outside that special set
has length 1 and is 2. Length 2 through 75 is length + 1. Length 76
through 255 is length + 2. Length 256 through 65535 is length + 3. A
longer payload is length + 5. The byte 0x00 is 2. The byte 0x01 is 1,
while explicit_push_size(1) is 2. It does not build the push bytes.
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
    "bk-canonicalsize-vcenv.json",
    "bk-canonicalsize-vcenv-dump.py",
    "bk-canonicalsize-vcenv.cmd",
)


def canonical_data_size(data):
    n = len(data)
    if n == 0:
        return 1
    if n == 1 and 1 <= data[0] <= 16:
        return 1
    if n == 1 and data[0] == 0x81:
        return 1
    if n <= 75:
        return n + 1
    if n <= 255:
        return n + 2
    if n <= 65535:
        return n + 3
    return n + 5


def expect(data, encoded):
    got = canonical_data_size(data)
    if got != encoded:
        raise SystemExit("canonical data size diverged for %s: %s" % (data.hex(), got))


def prove():
    passed = 0
    pins = (
        (b"", 1),
        (bytes.fromhex("01"), 1),
        (bytes.fromhex("10"), 1),
        (bytes.fromhex("81"), 1),
        (bytes.fromhex("00"), 2),
        (bytes.fromhex("11"), 2),
        (bytes.fromhex("80"), 2),
        (bytes.fromhex("0000"), 3),
        (bytes([0x2A]) * 75, 76),
        (bytes([0x2A]) * 76, 78),
        (bytes([0x2A]) * 255, 257),
        (bytes([0x2A]) * 256, 259),
        (bytes([0x2A]) * 65535, 65538),
        (bytes([0x2A]) * 65536, 65541),
        (bytes.fromhex("82"), 2),
        (bytes.fromhex("ff"), 2),
        (bytes.fromhex("0100"), 3),
        (bytes([0x2A]) * 2, 3),
        (bytes([0x2A]) * 74, 75),
        (bytes([0x2A]) * 254, 256),
        (bytes([0x2A]) * 257, 260),
    )
    for data, encoded in pins:
        expect(data, encoded)
        passed += 1
    for value in range(1, 17):
        expect(bytes([value]), 1)
        passed += 1
    if canonical_data_size(bytes.fromhex("01")) == 2:
        raise SystemExit("byte 0x01 used the explicit length form")
    if canonical_data_size(bytes.fromhex("81")) == 2:
        raise SystemExit("byte 0x81 used the explicit length form")
    passed += 2
    source = (HERE / "size.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn canonical_data_size(data: [u8]) -> u64",
        "let n = data.len()",
        "n == 0",
        "return 1",
        "data[0] >= 1 && data[0] <= 16",
        "data[0] == 0x81",
        "n <= 75",
        "return n + 1",
        "n <= 255",
        "return n + 2",
        "n <= 65535",
        "return n + 3",
        "return n + 5",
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
        if banned in source:
            raise SystemExit("size.blood builds push bytes via %s" % banned)
    for token in (
        "canonical_data_size([]) == 1",
        "canonical_data_size([0x01]) == 1",
        "canonical_data_size([0x10]) == 1",
        "canonical_data_size([0x81]) == 1",
        "canonical_data_size([0x00]) == 2",
        "canonical_data_size([0x11]) == 2",
        "canonical_data_size([0x80]) == 2",
        "canonical_data_size([0x00, 0x00]) == 3",
        "canonical_data_size(repeat_byte(75, 0x2a)) == 76",
        "canonical_data_size(repeat_byte(76, 0x2a)) == 78",
        "canonical_data_size(repeat_byte(255, 0x2a)) == 257",
        "canonical_data_size(repeat_byte(256, 0x2a)) == 259",
        "canonical_data_size(repeat_byte(65535, 0x2a)) == 65538",
        "canonical_data_size(repeat_byte(65536, 0x2a)) == 65541",
        "canonical_data_size([0x01]) != 2",
        "canonical_data_size([0x81]) != 2",
        "canonical_data_size(raw) == 1",
        "canonical_data_size([0x82]) == 2",
        "canonical_data_size([0xff]) == 2",
        "canonical_data_size([0x01, 0x00]) == 3",
        "canonical_data_size(repeat_byte(74, 0x2a)) == 75",
        "canonical_data_size(repeat_byte(254, 0x2a)) == 256",
        "canonical_data_size(repeat_byte(257, 0x2a)) == 260",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    if "not a script engine" not in readme or "not a signer" not in readme:
        raise SystemExit("readme missing the scope limit")
    if "does not build the push bytes" not in readme:
        raise SystemExit("readme missing the size-only note")
    if "explicit_push_size(1)" not in readme or "size 1" not in readme:
        raise SystemExit("readme missing the length-1 distinction")
    if "current_adoption_allowed" not in readme or "live_sync_enabled" not in readme:
        raise SystemExit("readme missing the closed gates")
    for pin in (
        "empty is 1",
        "01 is 1",
        "10 is 1",
        "81 is 1",
        "00 is 2",
        "11 is 2",
        "80 is 2",
        "0000 are 3",
        "75 bytes are 76",
        "76 bytes are 78",
        "255 bytes are 257",
        "256 bytes are 259",
        "65535 bytes are 65538",
        "65536 bytes are 65541",
    ):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent canonical data size")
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
