"""Independent oracle for the output script public key byte total.

Python checks the pinned 2-plus-length sums. No network and no transaction
estimate.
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
    "bk-spkbytes-vcenv.json",
    "bk-spkbytes-vcenv-dump.py",
    "bk-spkbytes-vcenv.cmd",
)

LEN_LIMIT = 18446744073709551613
U64_MAX = 18446744073709551615


def script_public_key_byte_total(script_lens):
    total = 0
    for script_len in script_lens:
        if script_len > LEN_LIMIT:
            return None
        contribution = 2 + script_len
        if total > U64_MAX - contribution:
            return None
        total = total + contribution
    return total


def prove():
    passed = 0
    pins = (
        ([], 0),
        ([0], 2),
        ([34], 36),
        ([0, 0], 4),
        ([34, 1], 39),
        ([LEN_LIMIT], U64_MAX),
    )
    for script_lens, expected in pins:
        got = script_public_key_byte_total(script_lens)
        if got != expected:
            raise SystemExit("scripts %s diverged: %s" % (script_lens, got))
        passed += 1
    rejects = (
        [LEN_LIMIT + 1],
        [LEN_LIMIT, 0],
    )
    for script_lens in rejects:
        if script_public_key_byte_total(script_lens) is not None:
            raise SystemExit("scripts %s were accepted" % (script_lens,))
        passed += 1
    if script_public_key_byte_total([0]) != 2:
        raise SystemExit("a zero length skipped the version bytes")
    passed += 1
    source = (HERE / "script_public_key_bytes.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn script_public_key_byte_total(script_lens: [u64]) -> Option<u64>",
        "let total: u64 = 0",
        "for script_len in script_lens",
        "if script_len > LEN_LIMIT",
        "let contribution: u64 = VERSION_BYTES + script_len",
        "if total > U64_MAX - contribution",
        "total = total + contribution",
        "return .Some(total)",
        "priv const VERSION_BYTES: u64 = 2",
        "priv const LEN_LIMIT: u64 = 18446744073709551613",
        "priv const U64_MAX: u64 = 18446744073709551615",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("script_public_key_bytes.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("script_public_key_bytes.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    if "sign" in source:
        raise SystemExit("script_public_key_bytes.blood contains sign")
    for banned in ("blake2b", "blake3", "std.hash", "std.crypto"):
        if banned in source:
            raise SystemExit("script_public_key_bytes.blood contains %s" % banned)
    for token in (
        "let empty: [u64] = []",
        "script_public_key_byte_total(empty)",
        "empty_total == 0",
        "script_public_key_byte_total([0u64])",
        "one_zero == 2",
        "script_public_key_byte_total([34u64])",
        "wide == 36",
        "script_public_key_byte_total([0u64, 0])",
        "two_zero == 4",
        "script_public_key_byte_total([34u64, 1])",
        "mixed == 39",
        "script_public_key_byte_total([18446744073709551613u64])",
        "top == 18446744073709551615",
        "script_public_key_byte_total([18446744073709551614u64]) is .None",
        "script_public_key_byte_total([18446744073709551613u64, 0]) is .None",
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
    for pin in ("36", "39", "18446744073709551613", "18446744073709551614", "18446744073709551615"):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    if "does not multiply by a mass per byte" not in readme:
        raise SystemExit("readme missing the mass limit")
    if "does not estimate a transaction" not in readme:
        raise SystemExit("readme missing the transaction limit")
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent script public key byte total")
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
