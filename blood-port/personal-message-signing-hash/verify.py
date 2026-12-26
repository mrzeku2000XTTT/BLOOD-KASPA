"""Independent oracle for PersonalMessageSigningHash.

Python hashlib.blake2b keyed mode is checked against the published
Rusty Kaspa TransactionSigningHash empty digest, then used to recompute
every PersonalMessageSigningHash vector embedded in tests.blood.
No network, no signing key, and no signature.
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOMAIN = b"PersonalMessageSigningHash"
SIGNING = b"TransactionSigningHash"
SIGNING_EMPTY = "34c75037ad62740d4b3228f88f844f7901c07bfacd55a045be518eabc15e52ce"
VCVARS = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
CLANG = r"C:\Program Files\LLVM\bin\clang.exe"
SCRATCH = (
    "bk-pmsh-vcenv.json",
    "bk-pmsh-vcenv-dump.py",
    "bk-pmsh-vcenv.cmd",
)


def digest(message, key):
    return hashlib.blake2b(message, digest_size=32, key=key).hexdigest()


def prove():
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    source = (HERE / "hash.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    pairs = re.findall(r'expect\(b"([0-9a-f]*)", b"([0-9a-f]{64})"\)', tests)
    if len(pairs) < 10:
        raise SystemExit("tests are missing vectors")
    if digest(b"", SIGNING) != SIGNING_EMPTY:
        raise SystemExit("python blake2b key mode diverged from the published signing hash")
    if digest(b"", DOMAIN) == SIGNING_EMPTY:
        raise SystemExit("personal domain collided with TransactionSigningHash")
    seen = set()
    for message_hex, hash_hex in pairs:
        message = bytes.fromhex(message_hex)
        got = digest(message, DOMAIN)
        if got != hash_hex:
            raise SystemExit("vector diverged %s" % hash_hex)
        if hash_hex in seen:
            raise SystemExit("duplicate digest")
        seen.add(hash_hex)
        if digest(message, SIGNING) == got:
            raise SystemExit("domain separation failed")
    hello = bytes.fromhex("48656c6c6f204b6173706121")
    if digest(b"Hello" + b" Kaspa!", DOMAIN) != digest(hello, DOMAIN):
        raise SystemExit("joined bytes diverged")
    if len(DOMAIN) != 26 or DOMAIN.decode("ascii") != "PersonalMessageSigningHash":
        raise SystemExit("domain bytes diverged")
    for token in (
        'std.crypto.blake2b_keyed(b"PersonalMessageSigningHash", message, 32)',
        "if digest.len() != 32 { return .None }",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("hash.blood missing %s" % token)
    for token in (
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
        "not_transaction_signing_domain",
        "joined_bytes_match_hello",
        SIGNING_EMPTY,
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    if "Not a signer" in readme or "not message signing" not in readme:
        raise SystemExit("readme missing the scope limit")
    if "current_adoption_allowed" not in readme or "live_sync_enabled" not in readme:
        raise SystemExit("readme missing the closed gates")
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent personal-message signing hash")
    print("PASS vectors", len(pairs))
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
