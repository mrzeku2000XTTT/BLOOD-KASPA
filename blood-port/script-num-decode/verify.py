"""Independent oracle for deserialize_i64 script-number bytes.

Python checks the same rules as script_num_decode. More than 8 bytes is
none. Empty is 0. The last byte high bit is the sign. Extra zero high
bytes are accepted. No network.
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
    "bk-scriptnumdec-vcenv.json",
    "bk-scriptnumdec-vcenv-dump.py",
    "bk-scriptnumdec-vcenv.cmd",
)
I64_MAX = 9223372036854775807


def hx(text):
    if text == "":
        return []
    raw = bytes.fromhex(text)
    return list(raw)


# Pinned Rusty Kaspa v2.3.0 test_deserialize rows, plus the required pins
# 16, 255, 0080, and nine zero bytes.
CASES = [
    (hx(""), 0),
    (hx("01"), 1),
    (hx("81"), -1),
    (hx("10"), 16),
    (hx("7f"), 127),
    (hx("8000"), 128),
    (hx("ff"), -127),
    (hx("8080"), -128),
    (hx("ff00"), 255),
    (hx("0001"), 256),
    (hx("8100"), 129),
    (hx("0100"), 1),
    (hx("0080"), 0),
    ([0, 0, 0, 0, 0, 0, 0, 0, 0], None),
    (hx("80"), 0),
    (hx("8180"), -129),
    (hx("0081"), -256),
    (hx("ff7f"), 32767),
    (hx("ffff"), -32767),
    (hx("008000"), 32768),
    (hx("008080"), -32768),
    (hx("ffff00"), 65535),
    (hx("ffff80"), -65535),
    (hx("000008"), 524288),
    (hx("000088"), -524288),
    (hx("000070"), 7340032),
    (hx("0000f0"), -7340032),
    (hx("00008000"), 8388608),
    (hx("00008080"), -8388608),
    (hx("ffffff7f"), 2147483647),
    (hx("ffffffff"), -2147483647),
    (hx("00"), 0),
    (hx("7f00"), 127),
    (hx("800000"), 128),
    (hx("810000"), 129),
    (hx("000100"), 256),
    (hx("ff7f00"), 32767),
    (hx("00800000"), 32768),
    (hx("ffff0000"), 65535),
    (hx("00000800"), 524288),
    (hx("00007000"), 7340032),
    (hx("0000008000"), 2147483648),
    (hx("0000008080"), -2147483648),
    (hx("0000009000"), 2415919104),
    (hx("0000009080"), -2415919104),
    (hx("ffffffff00"), 4294967295),
    (hx("ffffffff80"), -4294967295),
    (hx("0000000001"), 4294967296),
    (hx("0000000081"), -4294967296),
    (hx("ffffffffffff00"), 281474976710655),
    (hx("ffffffffffff80"), -281474976710655),
    (hx("ffffffffffffff00"), 72057594037927935),
    (hx("ffffffffffffff80"), -72057594037927935),
    (hx("ffffffffffffff7f"), I64_MAX),
    (hx("ffffffffffffffff"), -I64_MAX),
    (hx("000000000000008080"), None),
    ([0, 0, 0, 0, 0, 0, 0, 0], 0),
]


def script_num_decode(data):
    if len(data) > 8:
        return None
    if len(data) == 0:
        return 0
    msb = data[-1]
    sign = -1 if (msb & 128) != 0 else 1
    accum = msb & 127
    index = len(data) - 1
    while index > 0:
        index -= 1
        accum = (accum << 8) + data[index]
    return accum * sign


def prove():
    passed = 0
    for data, expect in CASES:
        got = script_num_decode(data)
        if got != expect:
            raise SystemExit("decode diverged for %s: %s" % (data, got))
        passed += 1
    pins = {
        "": 0,
        "01": 1,
        "81": -1,
        "10": 16,
        "7f": 127,
        "8000": 128,
        "ff": -127,
        "8080": -128,
        "ff00": 255,
        "0001": 256,
        "8100": 129,
        "0100": 1,
        "0080": 0,
    }
    for text, expect in pins.items():
        if script_num_decode(hx(text)) != expect:
            raise SystemExit("pin diverged for %s" % text)
    if script_num_decode([0] * 9) is not None:
        raise SystemExit("nine zero bytes was accepted")
    if script_num_decode([0] * 8) != 0:
        raise SystemExit("eight zero bytes was rejected")
    source = (HERE / "decode.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn script_num_decode(bytes: [u8]) -> Option<i64>",
        "if bytes.len() > 8",
        "return .None",
        "return .Some(0)",
        "(msb & 127)",
        "(msb & 128) != 0",
        "(accum << 8) + bytes[i].to_i64()",
        "return .Some(accum * sign)",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("decode.blood missing %s" % token)
    if source.count("return .None") != 1:
        raise SystemExit("decode.blood has more than one none path")
    for banned in ("script_num_minimal", "small_int_opcode", "OpData", "let mut"):
        if banned in source or banned in tests:
            raise SystemExit("package contains %s" % banned)
    for token in (
        "script_num_decode([])",
        "script_num_decode([0x01])",
        "script_num_decode([0x81])",
        "script_num_decode([0x10])",
        "script_num_decode([0x7f])",
        "script_num_decode([0x80, 0x00])",
        "script_num_decode([0xff])",
        "script_num_decode([0x80, 0x80])",
        "script_num_decode([0xff, 0x00])",
        "script_num_decode([0x00, 0x01])",
        "script_num_decode([0x81, 0x00])",
        "script_num_decode([0x01, 0x00])",
        "script_num_decode([0x00, 0x80])",
        "0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00",
        "is .None",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
        "std.i64.MAX",
        "std.i64.MIN + 1",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    if "not a script engine" not in readme or "not a signer" not in readme:
        raise SystemExit("readme missing the scope limit")
    if "not an encoder" not in readme:
        raise SystemExit("readme missing the encoder limit")
    if "current_adoption_allowed" not in readme or "live_sync_enabled" not in readme:
        raise SystemExit("readme missing the closed gates")
    if "NotMinimalData" not in readme:
        raise SystemExit("readme missing the width error name")
    if "Nine zero" not in readme:
        raise SystemExit("readme missing the nine-zero pin")
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent script-num decode")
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
