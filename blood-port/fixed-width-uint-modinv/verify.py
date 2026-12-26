"""Independent Uint192/256/320 modular-inverse reference.

Python math.gcd and pow are the oracle. This file does not contact a network
and does not sign or spend funds.
"""
import hashlib
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
WIDTHS = (24, 32, 40)
VCVARS = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
CLANG = r"C:\Program Files\LLVM\bin\clang.exe"
VECTORS = (
    (24, (1 << 128) + 3, (1 << 192) - 159),
    (32, (1 << 200) + 17, (1 << 256) - 189),
    (40, (1 << 240) + 99, (1 << 320) - 357),
)


def modinv(value, modulus):
    if modulus == 0 or value == 0 or value >= modulus:
        return None
    if math.gcd(value, modulus) != 1:
        return None
    return pow(value, -1, modulus)


def prove():
    small = (
        (3, 10, 7),
        (4, 10, None),
        (0, 10, None),
        (8, 7, None),
        (1, 7, 1),
        (21, 49, None),
        (5, 8, 5),
        (9, 11, 5),
        (2, 9, 5),
        (9, 10, 9),
        (13, 10, None),
        (10, 10, None),
        (5, 0, None),
        (0, 1, None),
    )
    for value, modulus, want in small:
        if modinv(value, modulus) != want:
            raise SystemExit("small vector diverged")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    for width, value, modulus in VECTORS:
        got = modinv(value, modulus)
        if got is None or not (0 < got < modulus) or (value * got) % modulus != 1:
            raise SystemExit("wide vector diverged")
        if value.to_bytes(width, "big").hex() not in tests:
            raise SystemExit("tests missing value bytes")
        if modulus.to_bytes(width, "big").hex() not in tests:
            raise SystemExit("tests missing modulus bytes")
        if got.to_bytes(width, "big").hex() not in tests:
            raise SystemExit("tests missing inverse bytes")
    rng = random.Random(192256320)
    for width in WIDTHS:
        space = 1 << (width * 8)
        for _ in range(300):
            modulus = rng.randrange(space)
            value = rng.randrange(space)
            got = modinv(value, modulus)
            unit = modulus != 0 and value != 0 and value < modulus and math.gcd(value, modulus) == 1
            if unit:
                if got is None or (value * got) % modulus != 1 or not (0 < got < modulus):
                    raise SystemExit("unit diverged")
            elif got is not None:
                raise SystemExit("non-unit returned a residue")
        below = rng.randrange(2, space)
        lifted = below + (space // 2)
        if lifted < space and modinv(lifted, below) is not None:
            raise SystemExit("unreduced value was accepted")
    source = (HERE / "uint.blood").read_text(encoding="utf-8")
    for token in (
        "n == 24 || n == 32 || n == 40",
        "m.is_zero() || a.is_zero() || a >= m",
        "old_r == std.bigint.BigInt.one()",
        "div_rem",
        "steps == 2048",
    ):
        if token not in source:
            raise SystemExit("uint.blood missing %s" % token)
    for token in (
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
        "be_u64(n, 13)",
        "be_u64(n, 8)",
        "013e83568c13e83568b979bfaa8b979bfc4475fc5bc4475f",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent fixed-width modular inverse")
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
    out = Path(tempfile.gettempdir()) / "bk-modinv-vcenv.json"
    helper = Path(tempfile.gettempdir()) / "bk-modinv-vcenv-dump.py"
    helper.write_bytes(
        ("import json, os, pathlib\npathlib.Path(%r).write_bytes(json.dumps(dict(os.environ)).encode())\n" % str(out)).encode("ascii")
    )
    script = Path(tempfile.gettempdir()) / "bk-modinv-vcenv.cmd"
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
