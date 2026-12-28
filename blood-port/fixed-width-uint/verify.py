"""Independent Uint192/256/320 overflow reference.

Python integers are the oracle. A second 32-bit-half carry is checked against
that oracle. This file does not contact a network and does not treat a byte
string as current blue work.
"""
import hashlib
import os
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MASK32 = (1 << 32) - 1
WIDTHS = (24, 32, 40)
VCVARS = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
CLANG = r"C:\Program Files\LLVM\bin\clang.exe"


def math_add(left, right, bits):
    modulus = 1 << bits
    total = left + right
    return total % modulus, total >= modulus


def math_sub(left, right, bits):
    modulus = 1 << bits
    if left >= right:
        return left - right, False
    return left + modulus - right, True


def half_add(lhs, rhs, carry):
    low = (lhs & MASK32) + (rhs & MASK32) + carry
    high = (lhs >> 32) + (rhs >> 32) + (low >> 32)
    return ((high & MASK32) << 32) | (low & MASK32), high >> 32


def half_sub(lhs, rhs, borrow):
    base = 1 << 32
    low_in = (lhs & MASK32) + base - (rhs & MASK32) - borrow
    if low_in < base:
        low = low_in
        low_borrow = 1
    else:
        low = low_in - base
        low_borrow = 0
    high_in = (lhs >> 32) + base - (rhs >> 32) - low_borrow
    if high_in < base:
        high = high_in
        high_borrow = 1
    else:
        high = high_in - base
        high_borrow = 0
    return (high << 32) | low, high_borrow


def limbs(value, count):
    return [(value >> (64 * index)) & ((1 << 64) - 1) for index in range(count)]


def limb_add(left, right, count):
    a = limbs(left, count)
    b = limbs(right, count)
    out = []
    carry = 0
    for index in range(count):
        word, carry = half_add(a[index], b[index], carry)
        out.append(word)
    value = 0
    for index, word in enumerate(out):
        value |= word << (64 * index)
    return value, carry != 0


def limb_sub(left, right, count):
    a = limbs(left, count)
    b = limbs(right, count)
    out = []
    borrow = 0
    for index in range(count):
        word, borrow = half_sub(a[index], b[index], borrow)
        out.append(word)
    value = 0
    for index, word in enumerate(out):
        value |= word << (64 * index)
    return value, borrow != 0


def prove():
    rng = random.Random(192256320)
    for width in WIDTHS:
        bits = width * 8
        count = width // 8
        modulus = 1 << bits
        samples = [0, 1, modulus - 1, (1 << 64) - 1, 1 << (bits - 1)]
        for _ in range(400):
            samples.append(rng.randrange(modulus))
        for left in samples:
            for right in (0, 1, modulus - 1, samples[-1]):
                left &= modulus - 1
                right &= modulus - 1
                if limb_add(left, right, count) != math_add(left, right, bits):
                    raise SystemExit("add diverged %s %s %s" % (width, left, right))
                if limb_sub(left, right, count) != math_sub(left, right, bits):
                    raise SystemExit("sub diverged %s %s %s" % (width, left, right))
    source = (HERE / "uint.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    if "4294967295" not in source or "4294967296" not in source:
        raise SystemExit("32-bit half carry missing")
    for token in ("192", "249", "256", "320", "current_adoption_allowed() == false", "live_sync_enabled() == false"):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    if "n != 24 && n != 32 && n != 40" not in source:
        raise SystemExit("width gate missing")
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent fixed-width add and subtract")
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
    out = Path(tempfile.gettempdir()) / "bk-uint-vcenv.json"
    helper = Path(tempfile.gettempdir()) / "bk-uint-vcenv-dump.py"
    helper.write_bytes(
        ("import json, os, pathlib\npathlib.Path(%r).write_bytes(json.dumps(dict(os.environ)).encode())\n" % str(out)).encode("ascii")
    )
    script = Path(tempfile.gettempdir()) / "bk-uint-vcenv.cmd"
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
