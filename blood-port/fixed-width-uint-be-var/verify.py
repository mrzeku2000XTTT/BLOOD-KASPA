"""Independent Uint192/Uint256/Uint320 variable-length big-endian oracle.

Python integers are the reference. Leading-zero stripping matches the
pinned Rusty Kaspa v2.3.0 math::uint to_be_bytes_var / from_be_bytes_var
loops. This file does not contact a network and does not treat any
byte string as current blue work.
"""
import hashlib
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
WIDTHS = (24, 32, 40)
VCVARS = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
CLANG = r"C:\Program Files\LLVM\bin\clang.exe"


def to_var(fixed):
    if len(fixed) not in WIDTHS:
        return None
    start = 0
    while start < len(fixed) and fixed[start] == 0:
        start += 1
    return fixed[start:]


def from_var(width, data):
    if width not in WIDTHS:
        return None
    if len(data) > width:
        return None
    return b"\x00" * (width - len(data)) + bytes(data)


def canonical(value, width):
    return value.to_bytes(width, "big").lstrip(b"\x00")


def prove():
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    source = (HERE / "uint.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    pairs = re.findall(r'expect_to\("([0-9a-f]*)", "([0-9a-f]*)"\)', tests)
    pads = re.findall(r'expect_from\((\d+), "([0-9a-f]*)", "([0-9a-f]*)"\)', tests)
    rejected = re.findall(r'expect_from_none\((\d+), "([0-9a-f]+)"\)', tests)
    bad_fixed = re.findall(r'expect_to_none\("([0-9a-f]+)"\)', tests)
    if len(pairs) < 30 or len(pads) < 12 or len(rejected) < 6 or len(bad_fixed) < 8:
        raise SystemExit("tests are missing vectors")
    seen = set()
    for fixed_hex, var_hex in pairs:
        fixed = bytes.fromhex(fixed_hex)
        width = len(fixed)
        value = int.from_bytes(fixed, "big")
        got = to_var(fixed)
        if got is None or got.hex() != var_hex or got != canonical(value, width):
            raise SystemExit("to_be_bytes_var diverged")
        if from_var(width, got) != fixed:
            raise SystemExit("round trip diverged")
        seen.add(width)
    if seen != set(WIDTHS):
        raise SystemExit("missing width")
    fitting_reject = 0
    for width_text, var_hex, fixed_hex in pads:
        width = int(width_text)
        data = bytes.fromhex(var_hex) if var_hex else b""
        fixed = bytes.fromhex(fixed_hex)
        value = int.from_bytes(data, "big")
        if from_var(width, data) != fixed or int.from_bytes(fixed, "big") != value:
            raise SystemExit("from_be_bytes_var diverged")
        if to_var(fixed) != canonical(value, width):
            raise SystemExit("pad strip diverged")
    for width_text, var_hex in rejected:
        width = int(width_text)
        data = bytes.fromhex(var_hex)
        if from_var(width, data) is not None or len(data) <= width:
            raise SystemExit("overlong accepted")
        if int.from_bytes(data, "big") < (1 << (width * 8)):
            fitting_reject += 1
    if fitting_reject < 3:
        raise SystemExit("length check not distinguished from magnitude")
    for fixed_hex in bad_fixed:
        if to_var(bytes.fromhex(fixed_hex)) is not None:
            raise SystemExit("bad width accepted")
    rng = random.Random(192256320)
    for width in WIDTHS:
        space = 1 << (width * 8)
        samples = [0, 1, 255, 256, space - 1, 1 << (width * 8 - 1), (1 << 64) + 0xFF]
        for _ in range(400):
            samples.append(rng.randrange(space))
        for value in samples:
            fixed = value.to_bytes(width, "big")
            stripped = to_var(fixed)
            if stripped != canonical(value, width):
                raise SystemExit("random strip diverged")
            if int.from_bytes(from_var(width, stripped), "big") != value:
                raise SystemExit("random pad diverged")
            forced = b"\x00" * (width + 1 - len(stripped)) + stripped
            if len(forced) != width + 1 or from_var(width, forced) is not None:
                raise SystemExit("random overlong diverged")
            if int.from_bytes(forced, "big") != value:
                raise SystemExit("overlong still the same integer")
            lead = b"\x00\x00" + stripped
            if len(lead) <= width:
                padded = from_var(width, lead)
                if int.from_bytes(padded, "big") != value or to_var(padded) != stripped:
                    raise SystemExit("leading zero diverged")
    for token in (
        "n != 24 && n != 32 && n != 40",
        "while start < n && be[start] == 0",
        "width != 24 && width != 32 && width != 40",
        "if n > width { return .None }",
    ):
        if token not in source:
            raise SystemExit("uint.blood missing %s" % token)
    for token in (
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
        "overlong_rejected_before_strip",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    if "not current blue work" not in readme:
        raise SystemExit("readme missing the blue-work limit")
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent fixed-width be var")
    print("PASS source ledger", len(ledger.read_bytes().splitlines()), "files")


def source_ledger():
    rows = []
    for path in sorted(HERE.rglob("*")):
        if not path.is_file() or path.name == "SOURCE-SHA256.txt" or "__pycache__" in path.parts or ".blood" in path.parts:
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
    return env


def native_env():
    out = Path(tempfile.gettempdir()) / "bk-bevar-vcenv.json"
    helper = Path(tempfile.gettempdir()) / "bk-bevar-vcenv-dump.py"
    helper.write_bytes(
        ("import json, os, pathlib\npathlib.Path(%r).write_bytes(json.dumps(dict(os.environ)).encode())\n" % str(out)).encode("ascii")
    )
    script = Path(tempfile.gettempdir()) / "bk-bevar-vcenv.cmd"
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
    return env


def run_blood(args, env):
    print("RUN", " ".join(args), flush=True)
    result = subprocess.run([blood_executable()] + args, cwd=HERE, env=env, check=False)
    if result.returncode != 0:
        raise SystemExit("blood failed %s" % result.returncode)


def run_engine(engine):
    prove()
    env = native_env() if engine == "native" else base_env()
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


def main():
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
