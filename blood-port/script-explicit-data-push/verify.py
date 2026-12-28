"""Independent oracle for ScriptBuilder::add_raw_data_with_data_opcode.

Python checks the explicit push-data bytes. Empty data is 00. Length 1
through 75 is the length byte then the payload. Length 76 through 255
is 4c, the length byte, then the payload. Length 256 through 65535 is
4d and a little-endian u16. Length 65536 through 4294967295 is 4e and a
little-endian u32. Payload 01 is 01 01, not opcode 51. Payload 81 is
01 81, not opcode 4f. The 65535 and 65536 checks are prefixes plus the
payload. No 65536-byte vector is built for Blood. No network.
"""
import hashlib
import os
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
VCVARS = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
CLANG = r"C:\Program Files\LLVM\bin\clang.exe"
SCRATCH = (
    "bk-explicitdata-vcenv.json",
    "bk-explicitdata-vcenv-dump.py",
    "bk-explicitdata-vcenv.cmd",
)


def prefix(n):
    if n == 0:
        return b"\x00"
    if 1 <= n <= 75:
        return bytes([n])
    if 76 <= n <= 255:
        return bytes([0x4C, n])
    if 256 <= n <= 65535:
        return b"\x4d" + struct.pack("<H", n)
    if 65536 <= n <= 4294967295:
        return b"\x4e" + struct.pack("<I", n)
    raise SystemExit("length outside explicit push data %s" % n)


def explicit_data_push(data):
    raw = bytes(data)
    n = len(raw)
    head = prefix(n)
    if n == 0:
        return head
    return head + raw


def expect(data, encoded):
    got = explicit_data_push(data)
    if got != encoded:
        raise SystemExit("explicit data push diverged for %s bytes" % len(data))


def prove():
    passed = 0
    expect(b"", b"\x00")
    passed += 1
    singles = {
        0x00: b"\x01\x00",
        0x01: b"\x01\x01",
        0x02: b"\x01\x02",
        0x10: b"\x01\x10",
        0x51: b"\x01\x51",
        0x81: b"\x01\x81",
    }
    for byte, encoded in singles.items():
        expect(bytes([byte]), encoded)
        passed += 1
    if explicit_data_push(b"\x01") == b"\x51":
        raise SystemExit("payload 01 used opcode 51")
    if explicit_data_push(b"\x81") == b"\x4f":
        raise SystemExit("payload 81 used opcode 4f")
    if explicit_data_push(b"\x10") == b"\x60":
        raise SystemExit("payload 10 used opcode 60")
    if explicit_data_push(b"\x02") == b"\x52":
        raise SystemExit("payload 02 used opcode 52")
    if explicit_data_push(b"\x00") == b"\x00":
        raise SystemExit("payload 00 used the empty opcode")
    passed += 5
    for byte in range(256):
        got = explicit_data_push(bytes([byte]))
        if got != bytes([1, byte]):
            raise SystemExit("length 1 diverged for %s" % byte)
        if 1 <= byte <= 16 and got == bytes([0x50 + byte]):
            raise SystemExit("length 1 used a small int opcode for %s" % byte)
        if byte == 0x81 and got == b"\x4f":
            raise SystemExit("length 1 used Op1Negate")
        passed += 1
    expect(b"\x10\x51", b"\x02\x10\x51")
    expect(b"\x00\x02", b"\x02\x00\x02")
    passed += 2
    expect(bytes([0x11]) * 75, bytes([75]) + bytes([0x11]) * 75)
    expect(bytes([0x22]) * 76, b"\x4c\x4c" + bytes([0x22]) * 76)
    expect(bytes([0x33]) * 255, b"\x4c\xff" + bytes([0x33]) * 255)
    expect(bytes([0x44]) * 256, b"\x4d\x00\x01" + bytes([0x44]) * 256)
    passed += 4
    large = (
        (65535, 0x55, b"\x4d\xff\xff"),
        (65536, 0x66, b"\x4e\x00\x00\x01\x00"),
    )
    for n, fill, head in large:
        blob = bytes([fill]) * n
        got = explicit_data_push(blob)
        if not got.startswith(head):
            raise SystemExit("prefix diverged for length %s" % n)
        if len(got) != len(head) + n:
            raise SystemExit("encoded length diverged for %s" % n)
        if got[len(head):] != blob:
            raise SystemExit("payload diverged for length %s" % n)
        passed += 1
    for n, head in (
        (0, b"\x00"),
        (1, b"\x01"),
        (75, b"\x4b"),
        (76, b"\x4c\x4c"),
        (255, b"\x4c\xff"),
        (256, b"\x4d\x00\x01"),
        (257, b"\x4d\x01\x01"),
        (65534, b"\x4d\xfe\xff"),
        (65535, b"\x4d\xff\xff"),
        (65536, b"\x4e\x00\x00\x01\x00"),
        (65537, b"\x4e\x01\x00\x01\x00"),
        (4294967295, b"\x4e\xff\xff\xff\xff"),
    ):
        if prefix(n) != head:
            raise SystemExit("prefix pin diverged for %s" % n)
        passed += 1
    source = (HERE / "push.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn explicit_data_push(data: [u8]) -> Vec<u8>",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
        "if n == 0",
        "out.push_byte(0u8)",
        "n <= 75",
        "out.push_byte(n.to_u8())",
        "n <= 255",
        "out.push_byte(0x4cu8)",
        "n <= 65535",
        "out.push_byte(0x4du8)",
        "out.push_u16_le(n.to_u16())",
        "out.push_byte(0x4eu8)",
        "out.push_u32_le(n.to_u32())",
        "out.push_bytes(data)",
        "add_raw_data_with_data_opcode",
        "2607c4629fe3eddad4e957247c6955358fc96e04",
        "1000000",
    ):
        if token not in source:
            raise SystemExit("push.blood missing %s" % token)
        passed += 1
    if source.count("//") != 1:
        raise SystemExit("push.blood comment count is not 1")
    passed += 1
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    passed += 1
    for banned in (
        "MAX_SCRIPTS_SIZE",
        "add_raw_data(",
        "canonical_data_size",
        "explicit_push_size",
    ):
        if banned in source or banned in tests:
            raise SystemExit("package uses %s" % banned)
        passed += 1
    for token in (
        "explicit_data_push(empty)",
        "enc0[0] == 0x00u8",
        "enc00[0] == 0x01u8",
        "enc00[1] == 0x00u8",
        "enc01[0] == 0x01u8",
        "enc01[1] == 0x01u8",
        "enc01[0] != 0x51u8",
        "enc02[1] == 0x02u8",
        "enc10[1] == 0x10u8",
        "enc10[0] != 0x60u8",
        "enc51[1] == 0x51u8",
        "enc81[1] == 0x81u8",
        "enc81[0] != 0x4fu8",
        "enc2[0] == 0x02u8",
        "enc2[1] == 0x10u8",
        "enc2[2] == 0x51u8",
        "filled(75, 0x11u8)",
        "enc75.len() == 76",
        "filled(76, 0x22u8)",
        "enc76[0] == 0x4cu8",
        "enc76[1] == 0x4cu8",
        "filled(255, 0x33u8)",
        "enc255[0] == 0x4cu8",
        "enc255[1] == 0xffu8",
        "filled(256, 0x44u8)",
        "enc256[0] == 0x4du8",
        "enc256[1] == 0x00u8",
        "enc256[2] == 0x01u8",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
        passed += 1
    if "65536" in tests or "65535" in tests:
        raise SystemExit("blood tests build a 65535 or 65536 vector")
    passed += 1
    lines = readme.splitlines()
    if not any("not a script engine" in line and "not a signer" in line for line in lines):
        raise SystemExit("readme does not keep both limits on one line")
    passed += 1
    for token in (
        "add_raw_data_with_data_opcode",
        "2607c4629fe3eddad4e957247c6955358fc96e04",
        "explicit_data_push",
        "01 01",
        "01 81",
        "01 00",
        "01 51",
        "4c 4c",
        "4c ff",
        "4d 00 01",
        "4d ff ff",
        "4e 00 00 01 00",
        "1000000",
        "current_adoption_allowed",
        "live_sync_enabled",
        "Op1Negate",
        "Op1 through Op16",
    ):
        if token not in readme:
            raise SystemExit("readme missing %s" % token)
        passed += 1
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    passed += 1
    print("PASS independent explicit data push")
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
