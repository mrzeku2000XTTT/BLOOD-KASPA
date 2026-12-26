"""Independent oracle for ScriptBuilder::add_u64.

Python trims high zero bytes from the 8-byte little-endian form, then
applies the same canonical push. Zero stays an empty payload. Empty is
0x00. A single byte 0x81 is 0x4f. A single byte from 1 through 16 is 0x50
plus that byte. Any other payload of 1 through 8 bytes starts with an
opcode equal to its length and then the bytes. It does not append a sign
byte. No network.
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
    "bk-locktime-vcenv.json",
    "bk-locktime-vcenv-dump.py",
    "bk-locktime-vcenv.cmd",
)


def lock_time_script(val):
    raw = []
    for i in range(8):
        raw.append((val >> (8 * i)) & 255)
    end = 8
    while end > 0 and raw[end - 1] == 0:
        end -= 1
    if end == 0:
        return bytes([0x00])
    if end == 1 and raw[0] == 0x81:
        return bytes([0x4F])
    if end == 1 and 1 <= raw[0] <= 16:
        return bytes([0x50 + raw[0]])
    return bytes([end]) + bytes(raw[:end])


def expect(val, encoded):
    got = lock_time_script(val)
    if got != encoded:
        raise SystemExit("lock time script diverged for %s: %s" % (val, got.hex()))


def prove():
    passed = 0
    pins = (
        (0, bytes.fromhex("00")),
        (1, bytes.fromhex("51")),
        (16, bytes.fromhex("60")),
        (17, bytes.fromhex("0111")),
        (129, bytes.fromhex("4f")),
        (128, bytes.fromhex("0180")),
        (255, bytes.fromhex("01ff")),
        (256, bytes.fromhex("020001")),
        (9223372036854775808, bytes.fromhex("080000000000000080")),
        (15, bytes.fromhex("5f")),
        (127, bytes.fromhex("017f")),
        (32768, bytes.fromhex("020080")),
        (0xFFEE, bytes.fromhex("02eeff")),
        (0xFFEEDD, bytes.fromhex("03ddeeff")),
        (0xFFEEDDCC, bytes.fromhex("04ccddeeff")),
        (0xFFEEDDCCBB, bytes.fromhex("05bbccddeeff")),
        (0xFFEEDDCCBBAA, bytes.fromhex("06aabbccddeeff")),
        (0xFFEEDDCCBBAA99, bytes.fromhex("0799aabbccddeeff")),
        (0xFFEEDDCCBBAA9988, bytes.fromhex("088899aabbccddeeff")),
        (0xFFFFFFFFFFFFFFFF, bytes.fromhex("08ffffffffffffffff")),
    )
    for val, encoded in pins:
        expect(val, encoded)
        passed += 1
    if lock_time_script(128) == bytes.fromhex("028000"):
        raise SystemExit("128 used the signed form")
    if lock_time_script(255) == bytes.fromhex("02ff00"):
        raise SystemExit("255 used the signed form")
    passed += 2
    source = (HERE / "lock.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn lock_time_script(val: u64) -> Vec<u8>",
        "raw.push(((val >> (8 * i)) & 255).to_u8())",
        "if raw[end - 1] != 0 { break }",
        "out.push(0x00)",
        "raw[0] == 0x81",
        "out.push(0x4f)",
        "raw[0] >= 1 && raw[0] <= 16",
        "raw[0].to_u64() + 0x50",
        "out.push(end.to_u8())",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("lock.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("lock.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    for token in (
        "lock_time_script(0)",
        "zero[0] == 0x00",
        "lock_time_script(1)",
        "one[0] == 0x51",
        "lock_time_script(16)",
        "sixteen[0] == 0x60",
        "lock_time_script(17)",
        "seventeen[1] == 0x11",
        "lock_time_script(129)",
        "negate[0] == 0x4f",
        "lock_time_script(128)",
        "one_two_eight[1] == 0x80",
        "lock_time_script(255)",
        "two_five_five[1] == 0xff",
        "lock_time_script(256)",
        "two_five_six[2] == 0x01",
        "lock_time_script(9223372036854775808)",
        "high[8] == 0x80",
        "lock_time_script(32768)",
        "wide[2] == 0x80",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    if "not a signer" not in readme or "not the explicit size counter" not in readme:
        raise SystemExit("readme missing the scope limit")
    if "does not append a sign byte" not in readme:
        raise SystemExit("readme missing the sign-byte note")
    if "current_adoption_allowed" not in readme or "live_sync_enabled" not in readme:
        raise SystemExit("readme missing the closed gates")
    for pin in (
        "0 is 00",
        "1 is 51",
        "16 is 60",
        "17 is 0111",
        "129 is 4f",
        "128 is 0180",
        "255 is 01ff",
        "256 is 020001",
        "9223372036854775808 is 080000000000000080",
    ):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent lock time script")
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
