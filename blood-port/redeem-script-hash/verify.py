"""Independent oracle for redeem_to_script_hash_script.

pay_to_script_hash_script in crypto/txscript/src/standard.rs at
2607c4629fe3eddad4e957247c6955358fc96e04 hashes the redeem script with
unkeyed BLAKE2b-256 and wraps the digest. The script is 0xaa, 0x20, the
32 digest bytes, and 0x87. The length is 35. Python checks
hashlib.blake2b(digest_size=32) of the empty redeem and of the single
byte 0x51. It does not accept a precomputed digest and does not build
an address. No network.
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
    "bk-redeemhash-vcenv.json",
    "bk-redeemhash-vcenv-dump.py",
    "bk-redeemhash-vcenv.cmd",
)
HASH_LINE = (
    "let hash = try { std.crypto.blake2b(redeem, 32)? } catch "
    "{ std.crypto.Blake2bError.InvalidOutputLength => return .None, "
    "std.crypto.Blake2bError.InvalidKeyLength => return .None }"
)


def redeem_to_script_hash_script(redeem):
    digest = hashlib.blake2b(redeem, digest_size=32).digest()
    return bytes([0xAA, 0x20]) + digest + bytes([0x87])


def prove():
    passed = 0
    empty = b""
    one = bytes([0x51])
    empty_script = redeem_to_script_hash_script(empty)
    one_script = redeem_to_script_hash_script(one)
    empty_digest = hashlib.blake2b(empty, digest_size=32).digest()
    one_digest = hashlib.blake2b(one, digest_size=32).digest()
    if empty_script[:2] != bytes([0xAA, 0x20]) or empty_script[-1:] != bytes([0x87]):
        raise SystemExit("empty script markers diverged")
    passed += 1
    if empty_script[2:34] != empty_digest or len(empty_script) != 35:
        raise SystemExit("empty redeem digest diverged")
    passed += 1
    if one_script[:2] != bytes([0xAA, 0x20]) or one_script[-1:] != bytes([0x87]):
        raise SystemExit("byte 0x51 script markers diverged")
    passed += 1
    if one_script[2:34] != one_digest or len(one_script) != 35:
        raise SystemExit("byte 0x51 digest diverged")
    passed += 1
    if empty_digest.hex() != "0e5751c026e543b2e8ab2eb06099daa1d1e5df47778f7787faab45cdf12fe3a8":
        raise SystemExit("empty digest pin diverged")
    passed += 1
    if one_digest.hex() != "ce57216285125006ec18197bd8184221cefa559bb0798410d99a5bba5b07cd1d":
        raise SystemExit("byte 0x51 digest pin diverged")
    passed += 1
    wrapped = bytes([0xAA, 0x20]) + empty_digest + bytes([0x87])
    rehashed = redeem_to_script_hash_script(empty_digest)
    if rehashed == wrapped:
        raise SystemExit("a precomputed digest was wrapped")
    passed += 1
    again = hashlib.blake2b(empty_digest, digest_size=32).digest()
    if rehashed[2:34] != again or again.hex() != "7c09f7c4d76ace86e1a7e1c7dc0a0c7edcaa8b284949320081131976a87760c3":
        raise SystemExit("thirty two byte input was not hashed")
    passed += 1
    source = (HERE / "redeem.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    if "sign" in source.lower():
        raise SystemExit("library source contains sign")
    passed += 1
    for banned in ("let mut", "script_class", "pay_to_address", "bech32"):
        if banned in source or banned in tests:
            raise SystemExit("package contains %s" % banned)
        passed += 1
    if source.count("pub fn") != 3:
        raise SystemExit("unexpected public function count")
    passed += 1
    for token in (
        "pub fn redeem_to_script_hash_script(redeem: [u8]) -> Option<Vec<u8>>",
        HASH_LINE,
        "out.push(0xaau8)",
        "out.push(0x20u8)",
        "out.push_bytes(hash)",
        "out.push(0x87u8)",
        "return .Some(out)",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
        "pay_to_script_hash_script",
        "2607c4629fe3eddad4e957247c6955358fc96e04",
        "does not take a precomputed digest",
        "does not build an address",
    ):
        if token not in source:
            raise SystemExit("redeem.blood missing %s" % token)
        passed += 1
    if source.count("//") != 1:
        raise SystemExit("redeem.blood comment count is not 1")
    passed += 1
    for token in (
        "redeem_to_script_hash_script(empty)",
        "script.len() == 35",
        "script[0] == 0xaau8",
        "script[1] == 0x20u8",
        "script[34] == 0x87u8",
        "0x0eu8, 0x57u8, 0x51u8, 0xc0u8",
        "redeem.push(0x51u8)",
        "0xceu8, 0x57u8, 0x21u8, 0x62u8",
        "redeem_to_script_hash_script(redeem)",
        "same_bytes(script[2..34].to_vec(), redeem) == false",
        "0x7cu8, 0x09u8, 0xf7u8, 0xc4u8",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
        passed += 1
    lines = readme.splitlines()
    if not any("not a script engine" in line and "not a signer" in line for line in lines):
        raise SystemExit("readme does not keep both limits on one line")
    passed += 1
    for token in (
        "pay_to_script_hash_script",
        "2607c4629fe3eddad4e957247c6955358fc96e04",
        "redeem_to_script_hash_script",
        "BLAKE2b-256",
        "0xaa",
        "0x20",
        "0x87",
        "0x51",
        "0e5751c026e543b2e8ab2eb06099daa1d1e5df47778f7787faab45cdf12fe3a8",
        "ce57216285125006ec18197bd8184221cefa559bb0798410d99a5bba5b07cd1d",
        "does not take a precomputed digest",
        "does not build an address",
        "current_adoption_allowed",
        "live_sync_enabled",
    ):
        if token not in readme:
            raise SystemExit("readme missing %s" % token)
        passed += 1
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    passed += 1
    print("PASS independent redeem script hash")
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
