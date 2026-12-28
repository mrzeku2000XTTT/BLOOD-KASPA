"""Independent oracle for serialize_i64 minimal script-number bytes.

Python checks the size-None path used by OpcodeData for i64, which
rejects an encoding longer than 8 bytes. Zero is empty. -1 is byte 129,
not opcode 79. The i64 minimum is none. No network.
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
    "bk-scriptnum-vcenv.json",
    "bk-scriptnum-vcenv-dump.py",
    "bk-scriptnum-vcenv.cmd",
)
I64_MIN = -9223372036854775808
I64_MAX = 9223372036854775807

# Pinned Rusty Kaspa v2.3.0 test_serialize rows, plus the required pins
# 16 and 255 that that table does not list.
CASES = [
    (0, []),
    (1, [0x01]),
    (-1, [0x81]),
    (16, [0x10]),
    (127, [0x7F]),
    (-127, [0xFF]),
    (128, [0x80, 0x00]),
    (-128, [0x80, 0x80]),
    (129, [0x81, 0x00]),
    (-129, [0x81, 0x80]),
    (255, [0xFF, 0x00]),
    (256, [0x00, 0x01]),
    (-256, [0x00, 0x81]),
    (32767, [0xFF, 0x7F]),
    (-32767, [0xFF, 0xFF]),
    (32768, [0x00, 0x80, 0x00]),
    (-32768, [0x00, 0x80, 0x80]),
    (65535, [0xFF, 0xFF, 0x00]),
    (-65535, [0xFF, 0xFF, 0x80]),
    (524288, [0x00, 0x00, 0x08]),
    (-524288, [0x00, 0x00, 0x88]),
    (7340032, [0x00, 0x00, 0x70]),
    (-7340032, [0x00, 0x00, 0xF0]),
    (8388608, [0x00, 0x00, 0x80, 0x00]),
    (-8388608, [0x00, 0x00, 0x80, 0x80]),
    (2147483647, [0xFF, 0xFF, 0xFF, 0x7F]),
    (-2147483647, [0xFF, 0xFF, 0xFF, 0xFF]),
    (2147483648, [0x00, 0x00, 0x00, 0x80, 0x00]),
    (-2147483648, [0x00, 0x00, 0x00, 0x80, 0x80]),
    (2415919104, [0x00, 0x00, 0x00, 0x90, 0x00]),
    (-2415919104, [0x00, 0x00, 0x00, 0x90, 0x80]),
    (4294967295, [0xFF, 0xFF, 0xFF, 0xFF, 0x00]),
    (-4294967295, [0xFF, 0xFF, 0xFF, 0xFF, 0x80]),
    (4294967296, [0x00, 0x00, 0x00, 0x00, 0x01]),
    (-4294967296, [0x00, 0x00, 0x00, 0x00, 0x81]),
    (281474976710655, [0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0x00]),
    (-281474976710655, [0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0x80]),
    (72057594037927935, [0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0x00]),
    (-72057594037927935, [0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0x80]),
    (I64_MAX, [0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0x7F]),
    (-I64_MAX, [0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF]),
]


def script_num_minimal(val):
    neg = val < 0
    mag = -val if neg else val
    out = []
    while mag != 0:
        out.append(mag & 255)
        mag >>= 8
    if out and (out[-1] & 128) != 0:
        out.append(0)
    if neg and out:
        out[-1] |= 128
    if len(out) > 8:
        return None
    return out


def prove():
    passed = 0
    for val, expect in CASES:
        got = script_num_minimal(val)
        if got != expect:
            raise SystemExit("bytes diverged for %s: %s" % (val, got))
        passed += 1
    if script_num_minimal(I64_MIN) is not None:
        raise SystemExit("i64 minimum was accepted")
    passed += 1
    if script_num_minimal(0) != []:
        raise SystemExit("zero was not empty")
    if script_num_minimal(1) != [0x01] or script_num_minimal(1) == [81]:
        raise SystemExit("one diverged from data byte 01")
    if script_num_minimal(-1) != [129] or script_num_minimal(-1) == [79]:
        raise SystemExit("-1 diverged from data byte 129")
    if script_num_minimal(16) != [0x10] or script_num_minimal(16) == [96]:
        raise SystemExit("sixteen diverged from data byte 10")
    if script_num_minimal(17) != [0x11]:
        raise SystemExit("seventeen diverged")
    source = (HERE / "minimal.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn script_num_minimal(val: i64) -> Option<Vec<u8>>",
        "1u64 << 63",
        "out.push((mag & 255).to_u8())",
        "out.push(0u8)",
        "out[j] |= 128",
        "if out.len() > 8",
        "return .None",
        "return .Some(move out)",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("minimal.blood missing %s" % token)
    for banned in ("small_int_opcode", "OpData", "Op1Negate"):
        if banned in source:
            raise SystemExit("minimal.blood contains %s" % banned)
    for token in (
        "same(one, [0x01])",
        "neg[0] == 129",
        "neg[0] != 79",
        "same(sixteen, [0x10])",
        "same(v128, [0x80, 0x00])",
        "same(n128, [0x80, 0x80])",
        "same(v255, [0xff, 0x00])",
        "same(v256, [0x00, 0x01])",
        "script_num_minimal(std.i64.MIN) is .None",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    if "not a script engine" not in readme or "not a signer" not in readme:
        raise SystemExit("readme missing the scope limit")
    if "current_adoption_allowed" not in readme or "live_sync_enabled" not in readme:
        raise SystemExit("readme missing the closed gates")
    if "129" not in readme or "79" not in readme:
        raise SystemExit("readme missing the -1 byte versus opcode distinction")
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent script-num bytes")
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
