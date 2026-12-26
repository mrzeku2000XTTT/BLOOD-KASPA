"""Independent oracle for zk tag block capacity.

Python checks truncating division of the caller compute limit by 140000
grams for tag 0x20 and by 250000 grams for every other tag. No network,
no script parse, and no script-unit price.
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
    "bk-zkcap-vcenv.json",
    "bk-zkcap-vcenv-dump.py",
    "bk-zkcap-vcenv.cmd",
)
GROTH16_TAG = 0x20
GROTH16_GRAMS = 140000
OTHER_TAG_GRAMS = 250000
U64_MAX = 18446744073709551615
PINS = (
    (0x20, 500000, 3),
    (0x21, 500000, 2),
    (0, 500000, 2),
    (0x20, 0, 0),
    (0x20, 139999, 0),
    (0x20, 140000, 1),
    (0x20, 280000, 2),
    (0x21, 250000, 1),
)


def zk_block_capacity(tag, compute_limit):
    if isinstance(tag, bool) or not isinstance(tag, int):
        raise SystemExit("tag is not an int")
    if isinstance(compute_limit, bool) or not isinstance(compute_limit, int):
        raise SystemExit("compute limit is not an int")
    if tag < 0 or tag > 255:
        raise SystemExit("tag is outside u8")
    if compute_limit < 0 or compute_limit > U64_MAX:
        raise SystemExit("compute limit is outside u64")
    grams = GROTH16_GRAMS if tag == GROTH16_TAG else OTHER_TAG_GRAMS
    return compute_limit // grams


def prove():
    passed = 0
    for tag, compute_limit, expected in PINS:
        got = zk_block_capacity(tag, compute_limit)
        if got != expected:
            raise SystemExit("pin %s %s diverged to %s" % (tag, compute_limit, got))
        passed += 1
    for tag in range(256):
        grams = GROTH16_GRAMS if tag == GROTH16_TAG else OTHER_TAG_GRAMS
        for compute_limit in (0, grams - 1, grams, grams * 2, 500000, U64_MAX):
            got = zk_block_capacity(tag, compute_limit)
            if got != compute_limit // grams:
                raise SystemExit("tag %s limit %s diverged to %s" % (tag, compute_limit, got))
            passed += 1
    if zk_block_capacity(0x20, 500000) == 500000 // 14000000:
        raise SystemExit("script units were priced")
    if zk_block_capacity(0x20, 500000) != 3:
        raise SystemExit("groth16 block capacity is not 3")
    if zk_block_capacity(0xFF, 500000) != 2:
        raise SystemExit("unknown tag did not use 250000 grams")
    passed += 3
    source = (HERE / "zk_block_capacity.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn zk_block_capacity(tag: u8, compute_limit: u64) -> u64",
        "GROTH16_TAG: u8 = 0x20u8",
        "GROTH16_GRAMS: u64 = 140000",
        "OTHER_TAG_GRAMS: u64 = 250000",
        "return compute_limit / grams",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("zk_block_capacity.blood missing %s" % token)
    if "9999" in source:
        raise SystemExit("library source adds the free allowance")
    if source.count("//") != 1:
        raise SystemExit("zk_block_capacity.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    if "sign" in source:
        raise SystemExit("zk_block_capacity.blood contains sign")
    for banned in ("blake2b", "blake3", "std.hash", "std.crypto"):
        if banned in source:
            raise SystemExit("zk_block_capacity.blood contains %s" % banned)
    for token in (
        "zk_block_capacity(0x20u8, 500000) == 3",
        "zk_block_capacity(0x21u8, 500000) == 2",
        "zk_block_capacity(0u8, 500000) == 2",
        "zk_block_capacity(0x20u8, 0) == 0",
        "zk_block_capacity(0x20u8, 139999) == 0",
        "zk_block_capacity(0x20u8, 140000) == 1",
        "zk_block_capacity(0x20u8, 280000) == 2",
        "zk_block_capacity(0x21u8, 250000) == 1",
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
    if "does not parse a script" not in readme:
        raise SystemExit("readme missing the script parse limit")
    if "does not price script units" not in readme:
        raise SystemExit("readme missing the script unit limit")
    for pin in (
        "140000",
        "250000",
        "500000",
        "139999",
        "280000",
        "0x20",
        "0x21",
    ):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent zk block capacity")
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
