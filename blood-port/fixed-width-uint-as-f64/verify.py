"""Independent Uint192/Uint320 as_f64 reference.

Python float is the oracle. The bit walk below is the pinned Rust
left-align and round-ties-to-even conversion, checked against float.
This file does not contact a network.
"""
import hashlib
import os
import random
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MASK = (1 << 64) - 1
WIDTHS = (24, 40)
VCVARS = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
CLANG = r"C:\Program Files\LLVM\bin\clang.exe"


def leading_zeros(word):
    if word == 0:
        return 64
    return 64 - word.bit_length()


def bit_length(limbs):
    index = len(limbs)
    while index > 0:
        index -= 1
        if limbs[index] != 0:
            return 64 * (index + 1) - leading_zeros(limbs[index])
    return 0


def shl_limbs(src, shift):
    count = len(src)
    amount = shift % (count * 64)
    words = amount // 64
    bits = amount % 64
    shifted = []
    for index in range(count):
        if index < words:
            shifted.append(0)
        else:
            shifted.append((src[index - words] << bits) & MASK)
    if bits == 0:
        return shifted
    leftover = 64 - bits
    out = []
    for index in range(count):
        if index > words:
            out.append((shifted[index] | (src[index - 1 - words] >> leftover)) & MASK)
        else:
            out.append(shifted[index])
    return out


def as_f64_bits(limbs):
    count = len(limbs)
    width = count * 64
    used = bit_length(limbs)
    if used == 0:
        return 0
    leading = width - used
    aligned = shl_limbs(limbs, leading)
    top = aligned[count - 1]
    mantissa = top >> 11
    highest_dropped = (top << 53) & MASK
    rest = (highest_dropped << 1) & MASK
    for word in aligned[:-1]:
        rest |= word
    round_up = 0
    if (highest_dropped >> 63) != 0:
        if rest != 0 or (mantissa & 1) == 1:
            round_up = 1
    exponent = width + 1021 - leading
    return ((exponent << 52) + (mantissa + round_up)) & MASK


def limbs_of(value, width):
    count = width // 8
    return [((value >> (64 * index)) & MASK) for index in range(count)]


def float_bits(value):
    return struct.unpack(">Q", struct.pack(">d", float(value)))[0]


def prove():
    fixed = (
        (24, 0, 0),
        (24, 1, 4607182418800017408),
        (24, 2, 4611686018427387904),
        (24, 3, 4613937818241073152),
        (24, 9007199254740993, 4845873199050653696),
        (24, 9007199254740995, 4845873199050653698),
        (24, (1 << 192) - 1, 5471873547255152640),
        (24, 1 << 191, 5467369947627782144),
        (24, (1 << 191) + 1, 5467369947627782144),
        (24, 1 << 100, 5057542381537067008),
        (24, (1 << 100) + (1 << 47), 5057542381537067008),
        (24, (1 << 100) + (1 << 47) + 1, 5057542381537067009),
        (40, 0, 0),
        (40, 1, 4607182418800017408),
        (40, (1 << 320) - 1, 6048334299558576128),
        (40, 1 << 319, 6043830699931205632),
        (40, (1 << 319) + 1, 6043830699931205632),
        (40, (1 << 100) + (1 << 47) + 1, 5057542381537067009),
    )
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    for width, value, want in fixed:
        got = as_f64_bits(limbs_of(value, width))
        if got != want or got != float_bits(value):
            raise SystemExit("fixed vector diverged")
        if value <= (1 << 64) - 1:
            if str(want) not in tests and want != 0:
                raise SystemExit("tests missing bits %s" % want)
        else:
            if value.to_bytes(width, "big").hex() not in tests:
                raise SystemExit("tests missing bytes")
            if str(want) not in tests:
                raise SystemExit("tests missing wide bits")
    rng = random.Random(192256320)
    for width in WIDTHS:
        space = 1 << (width * 8)
        samples = [0, 1, 2, 3, space - 1, 1 << (width * 8 - 1), (1 << (width * 8 - 1)) + 1]
        for _ in range(400):
            samples.append(rng.randrange(space))
        for value in samples:
            walked = as_f64_bits(limbs_of(value, width))
            native = float_bits(value)
            if walked != native:
                raise SystemExit("as_f64 diverged %s" % width)
    source = (HERE / "uint.blood").read_text(encoding="utf-8")
    for token in (
        "n != 24 && n != 40",
        "top >> 11",
        "top << 53",
        "width + 1021 - leading",
        "mantissa & 1",
    ):
        if token not in source:
            raise SystemExit("uint.blood missing %s" % token)
    for token in (
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
        "zeros(32)",
        "9007199254740993",
        "5057542381537067009u64",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent fixed-width as_f64")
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
    out = Path(tempfile.gettempdir()) / "bk-f64-vcenv.json"
    helper = Path(tempfile.gettempdir()) / "bk-f64-vcenv-dump.py"
    helper.write_bytes(
        ("import json, os, pathlib\npathlib.Path(%r).write_bytes(json.dumps(dict(os.environ)).encode())\n" % str(out)).encode("ascii")
    )
    script = Path(tempfile.gettempdir()) / "bk-f64-vcenv.cmd"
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
