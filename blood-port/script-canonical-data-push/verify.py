"""Independent oracle for ScriptBuilder::add_raw_data canonical pushes.

Python checks the same rule as canonical_data_push. Empty data is 0x00.
The single byte 0x81 is 0x4f. A single byte from 1 through 16 is 0x50
plus that value. Every other single byte is 0x01 followed by that byte.
Longer payloads use the length opcode, 0x4c, 0x4d, or 0x4e. There is no
script-size limit and no element-size limit. No network.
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
    "bk-canonicalpush-vcenv.json",
    "bk-canonicalpush-vcenv-dump.py",
    "bk-canonicalpush-vcenv.cmd",
)


def hx(text):
    if text == "":
        return b""
    return bytes.fromhex(text)


def canonical_data_push(data):
    n = len(data)
    if n == 0:
        return b"\x00"
    if n == 1:
        byte = data[0]
        if byte == 0x81:
            return b"\x4f"
        if 1 <= byte <= 16:
            return bytes([0x50 + byte])
    if n <= 75:
        return bytes([n]) + data
    if n <= 255:
        return bytes([0x4C, n]) + data
    if n <= 65535:
        return bytes([0x4D]) + n.to_bytes(2, "little") + data
    return bytes([0x4E]) + (n & 0xFFFFFFFF).to_bytes(4, "little") + data


def expect(data, encoded):
    got = canonical_data_push(data)
    if got != encoded:
        raise SystemExit("canonical push diverged for %s: %s" % (data.hex(), got.hex()))


def prove():
    passed = 0
    pins = [
        (b"", hx("00")),
        (hx("81"), hx("4f")),
        (hx("01"), hx("51")),
        (hx("10"), hx("60")),
        (hx("00"), hx("0100")),
        (hx("11"), hx("0111")),
        (hx("80"), hx("0180")),
        (hx("ff"), hx("01ff")),
        (hx("0000"), hx("020000")),
    ]
    for data, encoded in pins:
        expect(data, encoded)
        passed += 1
    for value in range(1, 17):
        expect(bytes([value]), bytes([0x50 + value]))
        passed += 1
    expect(hx("1181"), hx("021181"))
    passed += 1
    for length, prefix in (
        (2, hx("02")),
        (75, hx("4b")),
        (76, hx("4c4c")),
        (255, hx("4cff")),
        (256, hx("4d0001")),
        (65535, hx("4dffff")),
        (65536, hx("4e00000100")),
    ):
        payload = bytes([0x2A]) * length
        got = canonical_data_push(payload)
        if not got.startswith(prefix) or got[len(prefix):] != payload:
            raise SystemExit("length %s diverged: %s" % (length, got[:8].hex()))
        passed += 1
    if canonical_data_push(b"") == canonical_data_push(b"\x00"):
        raise SystemExit("the byte 0x00 was treated as the empty push")
    if canonical_data_push(bytes([0x2A]) * 65536)[:1] != b"\x4e":
        raise SystemExit("a payload longer than 65535 was rejected")
    source = (HERE / "push.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn canonical_data_push(data: [u8]) -> Vec<u8>",
        "out.push(0x00)",
        "data[0] == 0x81",
        "out.push(0x4f)",
        "data[0] >= 1 && data[0] <= 16",
        "0x50",
        "out.push(0x4c)",
        "out.push(0x4d)",
        "out.push(0x4e)",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("push.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("push.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    for banned in ("MAX_SCRIPTS_SIZE", "MAX_SCRIPT_ELEMENT_SIZE", "ElementExceedsMaxSize"):
        if banned in source or banned in tests:
            raise SystemExit("package imposes a size limit via %s" % banned)
    for token in (
        "canonical_data_push([])",
        "canonical_data_push([0x81])",
        "canonical_data_push([0x01])",
        "canonical_data_push([0x10])",
        "canonical_data_push([0x00])",
        "canonical_data_push([0x11])",
        "canonical_data_push([0x80])",
        "canonical_data_push([0x00, 0x00])",
        "repeat_byte(75, 0x2a)",
        "0x4b",
        "repeat_byte(76, 0x2a)",
        "0x4c",
        "repeat_byte(256, 0x2a)",
        "0x4d",
        "repeat_byte(65536, 0x2a)",
        "0x4e",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    if "not a script engine" not in readme or "not a signer" not in readme:
        raise SystemExit("readme missing the scope limit")
    if "no script-size limit" not in readme or "no element-size limit" not in readme:
        raise SystemExit("readme missing the unlimited push note")
    if "not the empty push" not in readme:
        raise SystemExit("readme missing the zero-byte note")
    if "current_adoption_allowed" not in readme or "live_sync_enabled" not in readme:
        raise SystemExit("readme missing the closed gates")
    if "4d0001" not in readme or "4c4c" not in readme or "020000" not in readme:
        raise SystemExit("readme missing a pin")
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent canonical data push")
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
