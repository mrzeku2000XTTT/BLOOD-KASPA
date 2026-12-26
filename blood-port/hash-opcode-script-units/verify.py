"""Independent oracle for hash opcode data-length script units.

Python checks HashOpcodePricing::script_units_for_data from
crypto/txscript/src/opcodes/mod.rs at
2607c4629fe3eddad4e957247c6955358fc96e04. Blake2b is 2 units per data
byte and saturates on u64 before the multiply. SHA256 and Blake3 are 1
and return the length. This charges the data length only. No hash and
no opcode implementation. No network.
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
    "bk-hashunits-vcenv.json",
    "bk-hashunits-vcenv-dump.py",
    "bk-hashunits-vcenv.cmd",
)

I64_MAX = 9223372036854775807
U64_MAX = 18446744073709551615
PINS = (
    (0, 0, 0, 0),
    (1, 2, 1, 1),
    (3, 6, 3, 3),
    (1000, 2000, 1000, 1000),
    (I64_MAX, 18446744073709551614, I64_MAX, I64_MAX),
    (I64_MAX + 1, U64_MAX, I64_MAX + 1, I64_MAX + 1),
    (U64_MAX, U64_MAX, U64_MAX, U64_MAX),
)


def blake2b_units(data_len):
    if data_len > I64_MAX:
        return U64_MAX
    return data_len * 2


def factor_one(data_len):
    return data_len


def wrapping_double(data_len):
    return (data_len * 2) & U64_MAX


def prove():
    passed = 0
    if I64_MAX * 2 != 18446744073709551614:
        raise SystemExit("i64 max doubled is not one below u64 max")
    if I64_MAX + 1 != 9223372036854775808:
        raise SystemExit("the saturate edge is not i64 max + 1")
    passed += 2
    for data_len, blake2b, sha256, blake3 in PINS:
        if blake2b_units(data_len) != blake2b:
            raise SystemExit("blake2b pin diverged for %s" % data_len)
        if factor_one(data_len) != sha256 or factor_one(data_len) != blake3:
            raise SystemExit("factor 1 pin diverged for %s" % data_len)
        if sha256 != data_len or blake3 != data_len:
            raise SystemExit("factor 1 is not the data length for %s" % data_len)
        passed += 3
    if wrapping_double(I64_MAX + 1) != 0:
        raise SystemExit("wrapping double of the saturate edge is not 0")
    if blake2b_units(I64_MAX + 1) != U64_MAX:
        raise SystemExit("blake2b wrapped the saturate edge")
    if wrapping_double(U64_MAX) != U64_MAX - 1:
        raise SystemExit("wrapping double of u64 max is not max - 1")
    if blake2b_units(U64_MAX) != U64_MAX:
        raise SystemExit("blake2b wrapped u64 max")
    if blake2b_units(I64_MAX) == U64_MAX:
        raise SystemExit("blake2b saturated i64 max")
    passed += 5
    source = (HERE / "units.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for signature in (
        "pub fn blake2b_script_units(data_len: u64) -> u64",
        "pub fn sha256_script_units(data_len: u64) -> u64",
        "pub fn blake3_script_units(data_len: u64) -> u64",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if signature not in source:
            raise SystemExit("units.blood missing %s" % signature)
        passed += 1
    guard = "if data_len > 9223372036854775807u64"
    saturate = "return 18446744073709551615u64"
    doubled = "return data_len * 2"
    blake2b_body = source.split("pub fn blake2b_script_units", 1)[1].split("pub fn sha256_script_units", 1)[0]
    if guard not in blake2b_body or saturate not in blake2b_body or doubled not in blake2b_body:
        raise SystemExit("units.blood missing the saturating double")
    if blake2b_body.find(guard) > blake2b_body.find(doubled):
        raise SystemExit("units.blood multiplies before the saturate guard")
    if blake2b_body.find(saturate) > blake2b_body.find(doubled):
        raise SystemExit("units.blood multiplies before returning the saturated value")
    passed += 3
    sha_body = source.split("pub fn sha256_script_units", 1)[1].split("pub fn blake3_script_units", 1)[0]
    blake3_body = source.split("pub fn blake3_script_units", 1)[1]
    if "return data_len" not in sha_body or "*" in sha_body:
        raise SystemExit("sha256 does not return the data length")
    if "return data_len" not in blake3_body or "*" in blake3_body:
        raise SystemExit("blake3 does not return the data length")
    passed += 2
    if source.count("//") != 1:
        raise SystemExit("units.blood comment count is not 1")
    passed += 1
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    passed += 1
    for token in (
        "HashOpcodePricing::script_units_for_data",
        "2607c4629fe3eddad4e957247c6955358fc96e04",
        "OpBlake2b is 0xaa",
        "OpBlake2bWithKey is 0xa7",
        "OpSHA256 is 0xa8",
        "OpBlake3 is 0xd9",
        "OpBlake3WithKey is 0xda",
        "does not hash the bytes",
        "does not implement those opcodes",
    ):
        if token not in source:
            raise SystemExit("units.blood missing %s" % token)
        passed += 1
    for banned in (
        "std.hash",
        "blake2b_simd",
        "Sha256",
        "hasher",
        "Params::new",
        "execute_opcode",
        "TxScriptEngine",
    ):
        if banned in source or banned in tests:
            raise SystemExit("package hashes or executes via %s" % banned)
        passed += 1
    for token in (
        "blake2b_script_units(0) == 0",
        "sha256_script_units(0) == 0",
        "blake3_script_units(0) == 0",
        "blake2b_script_units(1) == 2",
        "sha256_script_units(1) == 1",
        "blake3_script_units(1) == 1",
        "blake2b_script_units(3) == 6",
        "sha256_script_units(3) == 3",
        "blake3_script_units(3) == 3",
        "blake2b_script_units(1000) == 2000",
        "sha256_script_units(1000) == 1000",
        "blake3_script_units(1000) == 1000",
        "blake2b_script_units(9223372036854775807u64) == 18446744073709551614u64",
        "sha256_script_units(9223372036854775807u64) == 9223372036854775807u64",
        "blake3_script_units(9223372036854775807u64) == 9223372036854775807u64",
        "blake2b_script_units(9223372036854775808u64) == 18446744073709551615u64",
        "sha256_script_units(9223372036854775808u64) == 9223372036854775808u64",
        "blake3_script_units(9223372036854775808u64) == 9223372036854775808u64",
        "blake2b_script_units(18446744073709551615u64) == 18446744073709551615u64",
        "sha256_script_units(18446744073709551615u64) == 18446744073709551615u64",
        "blake3_script_units(18446744073709551615u64) == 18446744073709551615u64",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
        "blake2b_script_units(9223372036854775807u64) != 18446744073709551615u64",
        "sha256_script_units(1000) == 1000",
        "blake3_script_units(1000) == sha256_script_units(1000)",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
        passed += 1
    for token in (
        "HashOpcodePricing::script_units_for_data",
        "2607c4629fe3eddad4e957247c6955358fc96e04",
        "does not hash the bytes",
        "does not implement those opcodes",
        "current_adoption_allowed",
        "live_sync_enabled",
        "OpBlake2b",
        "0xaa",
        "OpBlake2bWithKey",
        "0xa7",
        "OpSHA256",
        "0xa8",
        "OpBlake3",
        "0xd9",
        "OpBlake3WithKey",
        "0xda",
        "18446744073709551614",
        "18446744073709551615",
        "9223372036854775807",
        "9223372036854775808",
        "data_len * 2",
    ):
        if token not in readme:
            raise SystemExit("readme missing %s" % token)
        passed += 1
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    passed += 1
    print("PASS independent hash opcode script units")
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
