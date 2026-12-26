"""Independent oracle for the standard script public key excess charge.

Python checks length saturating-subtract 35, then a checked multiply by
100. No network, no free allowance, and no whole-script mass price.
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
    "bk-spkexcess-vcenv.json",
    "bk-spkexcess-vcenv-dump.py",
    "bk-spkexcess-vcenv.cmd",
)
MAX_SIZE = 35
UNIT = 100
U64_MAX = 18446744073709551615
PINS = (
    (0, 0),
    (1, 0),
    (35, 0),
    (36, 100),
    (100, 6500),
    (1000000, 99996500),
    (184467440737095551, 18446744073709551600),
    (184467440737095552, None),
    (U64_MAX, None),
)


def standard_spk_excess_units(script_len):
    if isinstance(script_len, bool) or not isinstance(script_len, int):
        raise SystemExit("script length is not an int")
    if script_len < 0 or script_len > U64_MAX:
        raise SystemExit("script length is outside u64")
    grams = 0 if script_len <= MAX_SIZE else script_len - MAX_SIZE
    product = grams * UNIT
    if product > U64_MAX:
        return None
    return product


def prove():
    passed = 0
    for script_len in range(0, 201):
        got = standard_spk_excess_units(script_len)
        if script_len <= MAX_SIZE:
            if got != 0:
                raise SystemExit("short length %s diverged to %s" % (script_len, got))
        else:
            expect = (script_len - MAX_SIZE) * UNIT
            if got != expect:
                raise SystemExit("length %s diverged to %s" % (script_len, got))
        passed += 1
    for script_len, expected in PINS:
        got = standard_spk_excess_units(script_len)
        if got != expected:
            raise SystemExit("pin %s diverged to %s" % (script_len, got))
        passed += 1
    if standard_spk_excess_units(36) == 100 + 9999:
        raise SystemExit("free allowance was added")
    if standard_spk_excess_units(36) == 36 * UNIT:
        raise SystemExit("whole script length was priced")
    if standard_spk_excess_units(100) == 100 * UNIT:
        raise SystemExit("length 100 was priced as a whole script")
    if standard_spk_excess_units(U64_MAX) is not None:
        raise SystemExit("u64 maximum was not none")
    passed += 4
    source = (HERE / "standard_spk_excess_units.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn standard_spk_excess_units(script_len: u64) -> Option<u64>",
        "STANDARD_SCRIPT_PUB_KEY_MAX_SIZE: u64 = 35",
        "SCRIPT_UNITS_PER_GRAM: u64 = 100",
        "GRAM_LIMIT: u64 = 184467440737095516",
        "return .Some(grams * SCRIPT_UNITS_PER_GRAM)",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("standard_spk_excess_units.blood missing %s" % token)
    if "9999" in source:
        raise SystemExit("library source adds the free allowance")
    if source.count("//") != 1:
        raise SystemExit("standard_spk_excess_units.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    if "sign" in source:
        raise SystemExit("standard_spk_excess_units.blood contains sign")
    for banned in ("blake2b", "blake3", "std.hash", "std.crypto"):
        if banned in source:
            raise SystemExit("standard_spk_excess_units.blood contains %s" % banned)
    for token in (
        "standard_spk_excess_units(0)",
        "standard_spk_excess_units(35)",
        "standard_spk_excess_units(36)",
        "assert one == 100",
        "standard_spk_excess_units(100)",
        "assert mid == 6500",
        "standard_spk_excess_units(1000000)",
        "assert wide == 99996500",
        "standard_spk_excess_units(184467440737095551)",
        "assert top == 18446744073709551600",
        "standard_spk_excess_units(184467440737095552) == .None",
        "standard_spk_excess_units(18446744073709551615) == .None",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    scope = "not a script engine and not a signer"
    if not any(scope in line for line in readme.splitlines()):
        raise SystemExit("readme scope limit is not one line")
    if "current_adoption_allowed" not in readme or "live_sync_enabled" not in readme:
        raise SystemExit("readme missing the closed gates")
    for pin in (
        "35",
        "36",
        "100",
        "6500",
        "1000000",
        "99996500",
        "184467440737095551",
        "18446744073709551600",
        "184467440737095552",
        "18446744073709551615",
        "9999",
    ):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    if "does not add 9999" not in readme:
        raise SystemExit("readme missing the allowance limit")
    if "does not price a whole" not in readme:
        raise SystemExit("readme missing the whole script mass limit")
    if "checked multiply" not in readme:
        raise SystemExit("readme missing the checked multiply")
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent standard spk excess units")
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
