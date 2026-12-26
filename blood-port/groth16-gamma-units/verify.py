"""Independent oracle for the Groth16 gamma script-unit charge.

Python checks that an empty gamma count is rejected before the product,
that a public-input count whose successor is not the gamma count is
rejected before the product, and that a matching gamma count times
250000 stops at the u64 maximum. No key bytes, no proof, and no script
parse.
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
    "bk-g16gamma-vcenv.json",
    "bk-g16gamma-vcenv-dump.py",
    "bk-g16gamma-vcenv.cmd",
)
UNIT = 250000
U64_MAX = 18446744073709551615
PRODUCT_FIT_MAX = U64_MAX // UNIT
PINS = (
    (0, 0, None),
    (0, 1, 250000),
    (1, 2, 500000),
    (4, 5, 1250000),
    (5, 6, 1500000),
    (41, 42, 10500000),
    (0, 5, None),
    (73786976294837, 73786976294838, 18446744073709500000),
    (73786976294838, 73786976294839, U64_MAX),
    (U64_MAX, 1, None),
    (U64_MAX, 0, None),
)


def groth16_gamma_script_units(public_inputs, gamma_count):
    if isinstance(public_inputs, bool) or not isinstance(public_inputs, int):
        raise SystemExit("public inputs are not an int")
    if isinstance(gamma_count, bool) or not isinstance(gamma_count, int):
        raise SystemExit("gamma count is not an int")
    if public_inputs < 0 or public_inputs > U64_MAX:
        raise SystemExit("public inputs are outside u64")
    if gamma_count < 0 or gamma_count > U64_MAX:
        raise SystemExit("gamma count is outside u64")
    if gamma_count == 0:
        return None
    if public_inputs == U64_MAX:
        return None
    if public_inputs + 1 != gamma_count:
        return None
    product = gamma_count * UNIT
    if product > U64_MAX:
        return U64_MAX
    return product


def prove():
    passed = 0
    if PRODUCT_FIT_MAX != 73786976294838:
        raise SystemExit("fit maximum diverged")
    if 73786976294838 * UNIT != 18446744073709500000:
        raise SystemExit("fitting product diverged")
    if 73786976294839 * UNIT <= U64_MAX:
        raise SystemExit("overflow product was treated as a fit")
    passed += 3
    for public_inputs, gamma_count, expected in PINS:
        got = groth16_gamma_script_units(public_inputs, gamma_count)
        if got != expected:
            raise SystemExit(
                "pin %s %s diverged to %s" % (public_inputs, gamma_count, got)
            )
        passed += 1
    samples = (
        0,
        1,
        4,
        5,
        41,
        100,
        PRODUCT_FIT_MAX - 1,
        PRODUCT_FIT_MAX,
        PRODUCT_FIT_MAX + 1,
        U64_MAX - 1,
        U64_MAX,
    )
    for public_inputs in samples:
        if groth16_gamma_script_units(public_inputs, 0) is not None:
            raise SystemExit("empty gamma was priced for %s" % public_inputs)
        passed += 1
        if public_inputs == U64_MAX:
            if groth16_gamma_script_units(public_inputs, 1) is not None:
                raise SystemExit("maximum public inputs were priced")
            passed += 1
            continue
        match = groth16_gamma_script_units(public_inputs, public_inputs + 1)
        raw = (public_inputs + 1) * UNIT
        expect = U64_MAX if raw > U64_MAX else raw
        if match != expect:
            raise SystemExit("match %s diverged to %s" % (public_inputs, match))
        passed += 1
        if groth16_gamma_script_units(public_inputs, public_inputs) is not None:
            raise SystemExit("same count was priced for %s" % public_inputs)
        passed += 1
        if public_inputs + 2 <= U64_MAX:
            if groth16_gamma_script_units(public_inputs, public_inputs + 2) is not None:
                raise SystemExit("gap was priced for %s" % public_inputs)
            passed += 1
    if groth16_gamma_script_units(0, 0) == 0:
        raise SystemExit("empty gamma returned zero")
    if groth16_gamma_script_units(0, 5) == 1250000:
        raise SystemExit("mismatched gamma was priced")
    passed += 2
    source = (HERE / "groth16_gamma_units.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn groth16_gamma_script_units(public_inputs: u64, gamma_count: u64) -> Option<u64>",
        "GAMMA_ELEMENT_SCRIPT_UNITS: u64 = 250000",
        "U64_MAX: u64 = 18446744073709551615",
        "PRODUCT_FIT_MAX: u64 = 73786976294838",
        "if gamma_count == 0",
        "if public_inputs == U64_MAX",
        "if public_inputs + 1 != gamma_count",
        "if gamma_count > PRODUCT_FIT_MAX",
        "return .None",
        "return .Some(U64_MAX)",
        "return .Some(gamma_count * GAMMA_ELEMENT_SCRIPT_UNITS)",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("groth16_gamma_units.blood missing %s" % token)
    empty_at = source.index("if gamma_count == 0")
    max_at = source.index("if public_inputs == U64_MAX")
    succ_at = source.index("if public_inputs + 1 != gamma_count")
    prod_at = source.index("gamma_count * GAMMA_ELEMENT_SCRIPT_UNITS")
    if not (empty_at < max_at < succ_at < prod_at):
        raise SystemExit("rejection order is after the product")
    if "9999" in source:
        raise SystemExit("library source adds the free allowance")
    if source.count("//") != 1:
        raise SystemExit("groth16_gamma_units.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    if "sign" in source:
        raise SystemExit("groth16_gamma_units.blood contains sign")
    for banned in ("blake2b", "blake3", "std.hash", "std.crypto"):
        if banned in source:
            raise SystemExit("groth16_gamma_units.blood contains %s" % banned)
    for token in (
        "groth16_gamma_script_units(0u64, 0u64) == .None",
        "groth16_gamma_script_units(0u64, 1u64)",
        "one == 250000u64",
        "groth16_gamma_script_units(1u64, 2u64)",
        "two == 500000u64",
        "groth16_gamma_script_units(4u64, 5u64)",
        "five == 1250000u64",
        "groth16_gamma_script_units(5u64, 6u64)",
        "six == 1500000u64",
        "groth16_gamma_script_units(41u64, 42u64)",
        "forty_two == 10500000u64",
        "groth16_gamma_script_units(0u64, 5u64) == .None",
        "groth16_gamma_script_units(73786976294837u64, 73786976294838u64)",
        "fit == 18446744073709500000u64",
        "groth16_gamma_script_units(73786976294838u64, 73786976294839u64)",
        "top == 18446744073709551615u64",
        "groth16_gamma_script_units(18446744073709551615u64, 1u64) == .None",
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
    if "does not deserialize a key" not in readme:
        raise SystemExit("readme missing the key limit")
    if "does not verify a proof" not in readme:
        raise SystemExit("readme missing the proof limit")
    if "does not parse a script" not in readme:
        raise SystemExit("readme missing the script parse limit")
    for pin in (
        "250000",
        "500000",
        "1250000",
        "1500000",
        "10500000",
        "73786976294837",
        "73786976294838",
        "73786976294839",
        "18446744073709500000",
        "18446744073709551615",
    ):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent groth16 gamma script units")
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
