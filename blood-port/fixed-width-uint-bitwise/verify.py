"""Independent Uint192/256/320 bitwise reference.

Python integers are the oracle. This file does not contact a network and
does not treat a byte string as current blue work.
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
MASK64 = (1 << 64) - 1
WIDTHS = (24, 32, 40)
VCVARS = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
CLANG = r"C:\Program Files\LLVM\bin\clang.exe"


def limbs_of(value, count):
    return [(value >> (64 * index)) & MASK64 for index in range(count)]


def from_limbs(words):
    value = 0
    for index, word in enumerate(words):
        value |= (word & MASK64) << (64 * index)
    return value


def limb_and(left, right, count):
    return from_limbs([a & b for a, b in zip(limbs_of(left, count), limbs_of(right, count))])


def limb_or(left, right, count):
    return from_limbs([a | b for a, b in zip(limbs_of(left, count), limbs_of(right, count))])


def limb_xor(left, right, count):
    return from_limbs([a ^ b for a, b in zip(limbs_of(left, count), limbs_of(right, count))])


def limb_not(left, count):
    return from_limbs([(~a) & MASK64 for a in limbs_of(left, count)])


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
                if limb_and(left, right, count) != (left & right):
                    raise SystemExit("and diverged %s" % width)
                if limb_or(left, right, count) != (left | right):
                    raise SystemExit("or diverged %s" % width)
                if limb_xor(left, right, count) != ((left ^ right) & (modulus - 1)):
                    raise SystemExit("xor diverged %s" % width)
                if limb_not(left, count) != ((~left) & (modulus - 1)):
                    raise SystemExit("not diverged %s" % width)
                if limb_not(limb_not(left, count), count) != left:
                    raise SystemExit("not did not round-trip")
    source = (HERE / "uint.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    for token in ("n != 24 && n != 32 && n != 40", "a[i] & b[i]", "a[i] | b[i]", "a[i] ^ b[i]", "~a[i]"):
        if token not in source:
            raise SystemExit("uint.blood missing %s" % token)
    for token in ("0x7f", "0xfe", "0xaa", "current_adoption_allowed() == false", "live_sync_enabled() == false"):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent fixed-width bitwise operators")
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
    out = Path(tempfile.gettempdir()) / "bk-bits-vcenv.json"
    helper = Path(tempfile.gettempdir()) / "bk-bits-vcenv-dump.py"
    helper.write_bytes(
        ("import json, os, pathlib\npathlib.Path(%r).write_bytes(json.dumps(dict(os.environ)).encode())\n" % str(out)).encode("ascii")
    )
    script = Path(tempfile.gettempdir()) / "bk-bits-vcenv.cmd"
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
