"""Independent oracle for cumulative ProofOfWorkHash absorption.

Python hashlib.blake2b keyed by the 15 ASCII bytes ProofOfWorkHash
recomputes the hashers.rs blake2b domain. Each digest is the hash of
every chunk so far. Hashing only the last chunk must not match.
This is not pow_hashers.rs, not cSHAKE, and not the heavy-hash matrix.
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOMAIN = b"ProofOfWorkHash"
CHUNKS = [
    b"",
    bytes([1]),
    bytes.fromhex("05c77e2c4720528b7ad92b30347028d1b4538be748308830a8e285073c04a0cd"),
    bytes([0x2A]) * 64,
    bytes(8),
]
EXPECTED = [
    "811320908fee1ec62100566801f5866cfa5f5344e39e4fde4b1130337c63394f",
    "a5ca804716eb9fb06e3ea762f97f6e5e7800fad7707111299367d1c76292b0db",
    "012671e6516808f080db5d2b0918deec1645dd08f864e24210c6cbe06b06bd69",
    "af00ce27a00737571210d822e72d5a764980bd12f50634c2b0f058ae803949b5",
    "1162d12da7373c6b9ae97f5faee3a2b240168a9da6ea8a0b328f54c95ddef815",
]
VCVARS = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
CLANG = r"C:\Program Files\LLVM\bin\clang.exe"
SCRATCH = (
    "bk-powhc-vcenv.json",
    "bk-powhc-vcenv-dump.py",
    "bk-powhc-vcenv.cmd",
)


def digest(message):
    return hashlib.blake2b(message, digest_size=32, key=DOMAIN).hexdigest()


def prove():
    source = (HERE / "hash.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    if len(DOMAIN) != 15 or DOMAIN.decode("ascii") != "ProofOfWorkHash":
        raise SystemExit("domain bytes diverged")
    absorbed = b""
    for index, chunk in enumerate(CHUNKS):
        absorbed = absorbed + chunk
        got = digest(absorbed)
        if got != EXPECTED[index]:
            raise SystemExit("cumulative digest diverged")
    if digest(CHUNKS[-1]) == EXPECTED[-1]:
        raise SystemExit("last chunk alone matched the cumulative digest")
    if digest(CHUNKS[2]) == EXPECTED[2]:
        raise SystemExit("32-byte chunk alone matched the cumulative digest")
    if digest(CHUNKS[3]) == EXPECTED[3]:
        raise SystemExit("0x2a chunk alone matched the cumulative digest")
    if digest(CHUNKS[1]) != EXPECTED[1]:
        raise SystemExit("empty prefix should leave the 0x01 digest unchanged")
    lengths = [0, 1, 33, 97, 105]
    total = 0
    for index, chunk in enumerate(CHUNKS):
        total += len(chunk)
        if total != lengths[index]:
            raise SystemExit("absorbed length diverged")
    for token in (
        'std.crypto.blake2b_keyed_into(b"ProofOfWorkHash", data, mut out)',
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
        "state.absorbed.push_bytes(chunk)",
    ):
        if token not in source:
            raise SystemExit("hash.blood missing %s" % token)
    for token in EXPECTED:
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    for token in (
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
        "last_chunk_alone_differs",
        "pinned_cumulative",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    if "not cSHAKE" not in readme or "not the heavy-hash matrix" not in readme:
        raise SystemExit("readme missing the scope limit")
    if "current_adoption_allowed" not in readme or "live_sync_enabled" not in readme:
        raise SystemExit("readme missing the closed gates")
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent proof of work hash cumulative")
    print("PASS vectors", len(EXPECTED))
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
