"""Independent Uint192/256/320 multiply, divide, and shift reference.

Python integers are the oracle for low words, quotients, and remainders.
The pinned multiply loop is replayed separately because it does not flag
every partial product that sits past the last limb. This file does not
contact a network.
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
MASK64 = (1 << 64) - 1
U32_MAX = (1 << 32) - 1
WIDTHS = (24, 32, 40)
VCVARS = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
CLANG = r"C:\Program Files\LLVM\bin\clang.exe"


def limbs_of(value, count):
    return [(value >> (64 * index)) & MASK64 for index in range(count)]


def from_limbs(words):
    value = 0
    for index, word in enumerate(words):
        value |= word << (64 * index)
    return value


def mul_wide(a, b):
    a0, a1 = a & MASK32, a >> 32
    b0, b1 = b & MASK32, b >> 32
    p00, p01 = a0 * b0, a0 * b1
    p10, p11 = a1 * b0, a1 * b1
    col1 = (p00 >> 32) + (p01 & MASK32) + (p10 & MASK32)
    col2 = (p01 >> 32) + (p10 >> 32) + (p11 & MASK32) + (col1 >> 32)
    col3 = (p11 >> 32) + (col2 >> 32)
    lo = (p00 & MASK32) | ((col1 & MASK32) << 32)
    hi = (col2 & MASK32) | ((col3 & MASK32) << 32)
    return lo, hi


def add_u64_wide(lo, hi, extra):
    total = lo + extra
    return total & MASK64, hi + (total >> 64)


def rust_shift(words, shift, right):
    bits = len(words) * 64
    overflows = shift >= bits
    shift %= bits
    words_n = shift // 64
    bits_n = shift % 64
    out = [0] * len(words)
    if not right:
        for i in range(words_n, len(words)):
            out[i] = (words[i - words_n] << bits_n) & MASK64
        if bits_n:
            left_over = 64 - bits_n
            for i in range(words_n + 1, len(words)):
                out[i] |= words[i - 1 - words_n] >> left_over
    else:
        for i in range(words_n, len(words)):
            out[i - words_n] = words[i] >> bits_n
        if bits_n:
            left_over = 64 - bits_n
            for i in range(words_n + 1, len(words)):
                out[i - words_n - 1] |= (words[i] << left_over) & MASK64
    return from_limbs(out), overflows


def rust_mul(left, right, count):
    a = limbs_of(left, count)
    b = limbs_of(right, count)
    result = [0] * count
    carry_out = False
    for j in range(count):
        carry = 0
        i = 0
        while i + j < count:
            plo, phi = mul_wide(a[i], b[j])
            s1, h1 = add_u64_wide(plo, phi, result[i + j])
            s2, h2 = add_u64_wide(s1, h1, carry)
            result[i + j] = s2
            carry = h2
            i += 1
        carry_out = carry_out or carry != 0
    return from_limbs(result), carry_out


def math_mul_overflow(left, right, count):
    """Pinned loop with Python integers, not the 32-bit split."""
    a = limbs_of(left, count)
    b = limbs_of(right, count)
    result = [0] * count
    carry_out = False
    for j in range(count):
        carry = 0
        i = 0
        while i + j < count:
            nprod = a[i] * b[j] + result[i + j] + carry
            result[i + j] = nprod & MASK64
            carry = nprod >> 64
            i += 1
        carry_out = carry_out or carry != 0
    return from_limbs(result), carry_out


def carrying_mul_u64(value, other, count):
    words = limbs_of(value, count)
    carry = 0
    for i in range(count):
        plo, phi = mul_wide(words[i], other)
        words[i], carry = add_u64_wide(plo, phi, carry)
    return from_limbs(words), carry


def divmod_wide(hi, lo, divisor):
    rem = 0
    quot = 0
    for bit in range(128):
        if bit < 64:
            incoming = (hi >> (63 - bit)) & 1
        else:
            incoming = (lo >> (127 - bit)) & 1
        rem = ((rem << 1) | incoming) & ((1 << 65) - 1)
        if rem >= divisor:
            rem -= divisor
            quot = ((quot << 1) | 1) & MASK64
        else:
            quot = (quot << 1) & MASK64
    return quot, rem


def div_rem_u64(value, other, count):
    words = limbs_of(value, count)
    rem = 0
    for i in range(count - 1, -1, -1):
        words[i], rem = divmod_wide(rem, words[i], other)
    return from_limbs(words), rem


def div_rem(left, right):
    if right == 0:
        raise ZeroDivisionError
    if left.bit_length() < right.bit_length():
        return 0, left
    shift = left.bit_length() - right.bit_length()
    shift_copy = right << shift
    quot = 0
    sub = left
    while True:
        if sub >= shift_copy:
            quot |= 1 << shift
            sub -= shift_copy
        shift_copy >>= 1
        if shift == 0:
            break
        shift -= 1
    return quot, sub


def prove():
    rng = random.Random(192256320)
    for _ in range(2000):
        a = rng.randrange(1 << 64)
        b = rng.randrange(1 << 64)
        lo, hi = mul_wide(a, b)
        if (hi, lo) != divmod(a * b, 1 << 64):
            raise SystemExit("mul_wide diverged")
    for width in WIDTHS:
        bits = width * 8
        count = width // 8
        modulus = 1 << bits
        high = 1 << (bits - 64)
        low, flag = math_mul_overflow(high, high, count)
        if low != 0 or flag or high * high < modulus:
            raise SystemExit("high-limb square quirk missing %s" % width)
        samples = [0, 1, modulus - 1, (1 << 64) - 1, 1 << (bits - 1), high]
        for _ in range(80):
            samples.append(rng.randrange(modulus))
        for left in samples:
            for shift in (0, 1, 63, 64, bits - 1, bits, bits + 3, U32_MAX):
                masked = (left << (shift % bits)) % modulus
                got, overflow = rust_shift(limbs_of(left, count), shift, False)
                if got != masked or overflow != (shift >= bits):
                    raise SystemExit("shl diverged %s %s %s" % (width, shift, left))
                masked = left >> (shift % bits)
                got, overflow = rust_shift(limbs_of(left, count), shift, True)
                if got != masked or overflow != (shift >= bits):
                    raise SystemExit("shr diverged %s %s %s" % (width, shift, left))
            for other in (0, 1, 2, 3, (1 << 64) - 1, samples[-1] & MASK64):
                product = left * other
                got, carry = carrying_mul_u64(left, other, count)
                if got != product % modulus or carry != product // modulus:
                    raise SystemExit("mul_u64 diverged %s" % width)
                if other != 0:
                    quot, rem = div_rem_u64(left, other, count)
                    if quot != left // other or rem != left % other:
                        raise SystemExit("div_u64 diverged %s" % width)
            for right in (0, 1, modulus - 1, samples[-1]):
                got, flag = rust_mul(left, right, count)
                math_low, math_flag = math_mul_overflow(left, right, count)
                if got != (left * right) % modulus or (got, flag) != (math_low, math_flag):
                    raise SystemExit("mul diverged %s" % width)
                if right != 0 and div_rem(left, right) != (left // right, left % right):
                    raise SystemExit("div_rem diverged %s" % width)
    wide = (0x1234 << 128) + ((1 << 128) - 1)
    divisor = (1 << 64) - 2
    if div_rem(wide, divisor) != divmod(wide, divisor):
        raise SystemExit("wide fixture drifted")
    if divmod(wide, divisor) != (0x1235000000000000246A, 0x48D3):
        raise SystemExit("wide fixture drifted")
    source = (HERE / "uint.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    for token in ("4294967295", "mul_wide", "divmod_wide", "your_bits == 0", "n != 24 && n != 32 && n != 40"):
        if token not in source:
            raise SystemExit("uint.blood missing %s" % token)
    for token in ("4294967295", "0x5555555555555555", "0x48d3", "current_adoption_allowed() == false", "live_sync_enabled() == false"):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent fixed-width mul, div, and shift")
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
    out = Path(tempfile.gettempdir()) / "bk-muldiv-vcenv.json"
    helper = Path(tempfile.gettempdir()) / "bk-muldiv-vcenv-dump.py"
    helper.write_bytes(
        ("import json, os, pathlib\npathlib.Path(%r).write_bytes(json.dumps(dict(os.environ)).encode())\n" % str(out)).encode("ascii")
    )
    script = Path(tempfile.gettempdir()) / "bk-muldiv-vcenv.cmd"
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
