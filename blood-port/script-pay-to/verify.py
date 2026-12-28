"""Independent oracle for the three standard script templates.

pay_to_pub_key_script accepts only 32 bytes and wraps them as
0x20 || payload || 0xac. pay_to_pub_key_ecdsa_script accepts only 33
bytes and wraps them as 0x21 || payload || 0xab. pay_to_script_hash_script
accepts only 32 bytes and wraps them as 0xaa || 0x20 || hash || 0x87.
A wrong length is none. Python checks those pins. It does not hash.
No network.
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
    "bk-payto-vcenv.json",
    "bk-payto-vcenv-dump.py",
    "bk-payto-vcenv.cmd",
)


def pay_to_pub_key_script(payload):
    if len(payload) != 32:
        return None
    return bytes([0x20]) + payload + bytes([0xAC])


def pay_to_pub_key_ecdsa_script(payload):
    if len(payload) != 33:
        return None
    return bytes([0x21]) + payload + bytes([0xAB])


def pay_to_script_hash_script(script_hash):
    if len(script_hash) != 32:
        return None
    return bytes([0xAA, 0x20]) + script_hash + bytes([0x87])


def prove():
    passed = 0
    pub = bytes([0x11]) * 32
    ecdsa = bytes([0x22]) * 33
    script_hash = bytes([0x33]) * 32
    pub_script = pay_to_pub_key_script(pub)
    ecdsa_script = pay_to_pub_key_ecdsa_script(ecdsa)
    hash_script = pay_to_script_hash_script(script_hash)
    if pub_script != bytes([0x20]) + pub + bytes([0xAC]) or len(pub_script) != 34:
        raise SystemExit("pub key pin diverged")
    if pub_script[0] != 0x20 or pub_script[1:33] != pub or pub_script[33] != 0xAC:
        raise SystemExit("pub key bytes diverged")
    passed += 1
    if ecdsa_script != bytes([0x21]) + ecdsa + bytes([0xAB]) or len(ecdsa_script) != 35:
        raise SystemExit("ecdsa pin diverged")
    if ecdsa_script[0] != 0x21 or ecdsa_script[1:34] != ecdsa or ecdsa_script[34] != 0xAB:
        raise SystemExit("ecdsa bytes diverged")
    passed += 1
    if hash_script != bytes([0xAA, 0x20]) + script_hash + bytes([0x87]) or len(hash_script) != 35:
        raise SystemExit("script hash pin diverged")
    if hash_script[0:2] != bytes([0xAA, 0x20]) or hash_script[2:34] != script_hash or hash_script[34] != 0x87:
        raise SystemExit("script hash bytes diverged")
    passed += 1
    if hashlib.blake2b(b"\x51", digest_size=32).digest() == script_hash:
        raise SystemExit("script hash pin collided with a blake2b digest")
    passed += 1
    rejects = (
        (pay_to_pub_key_script, b"", None),
        (pay_to_pub_key_script, bytes([0x11]) * 31, None),
        (pay_to_pub_key_script, bytes([0x11]) * 33, None),
        (pay_to_pub_key_ecdsa_script, b"", None),
        (pay_to_pub_key_ecdsa_script, bytes([0x22]) * 32, None),
        (pay_to_pub_key_ecdsa_script, bytes([0x22]) * 34, None),
        (pay_to_script_hash_script, b"", None),
        (pay_to_script_hash_script, bytes([0x33]) * 31, None),
        (pay_to_script_hash_script, bytes([0x33]) * 33, None),
    )
    for fn, payload, expected in rejects:
        got = fn(payload)
        if got != expected:
            raise SystemExit("length pin diverged for %s len %s" % (fn.__name__, len(payload)))
        passed += 1
    source = (HERE / "pay_to.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn pay_to_pub_key_script(payload: [u8]) -> Option<Vec<u8>>",
        "pub fn pay_to_pub_key_ecdsa_script(payload: [u8]) -> Option<Vec<u8>>",
        "pub fn pay_to_script_hash_script(script_hash: [u8]) -> Option<Vec<u8>>",
        "payload.len() != 32",
        "payload.len() != 33",
        "script_hash.len() != 32",
        "out.push(0x20u8)",
        "out.push(0xacu8)",
        "out.push(0x21u8)",
        "out.push(0xabu8)",
        "out.push(0xaau8)",
        "out.push(0x87u8)",
        "out.push_bytes(payload)",
        "out.push_bytes(script_hash)",
        "return .None",
        "return .Some(out)",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
        "pay_to_pub_key",
        "pay_to_pub_key_ecdsa",
        "pay_to_script_hash",
        "2607c4629fe3eddad4e957247c6955358fc96e04",
        "do not hash",
        "do not build an address",
    ):
        if token not in source:
            raise SystemExit("pay_to.blood missing %s" % token)
        passed += 1
    if source.count("//") != 1:
        raise SystemExit("pay_to.blood comment count is not 1")
    passed += 1
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    passed += 1
    for banned in ("std.hash", "blake", "sha256", "dstack", "secp", "pay_to_address"):
        if banned in source or banned in tests:
            raise SystemExit("package contains %s" % banned)
        passed += 1
    for token in (
        "pay_to_pub_key_script(empty) == .None",
        "Vec.filled(31, 0x11u8)",
        "Vec.filled(33, 0x11u8)",
        "Vec.filled(32, 0x11u8)",
        "script.len() == 34",
        "script[0] == 0x20u8",
        "script[33] == 0xacu8",
        "script[i] == 0x11u8",
        "pay_to_pub_key_ecdsa_script(empty) == .None",
        "Vec.filled(32, 0x22u8)",
        "Vec.filled(34, 0x22u8)",
        "Vec.filled(33, 0x22u8)",
        "script.len() == 35",
        "script[0] == 0x21u8",
        "script[34] == 0xabu8",
        "script[i] == 0x22u8",
        "pay_to_script_hash_script(empty) == .None",
        "Vec.filled(31, 0x33u8)",
        "Vec.filled(33, 0x33u8)",
        "Vec.filled(32, 0x33u8)",
        "script[0] == 0xaau8",
        "script[1] == 0x20u8",
        "script[34] == 0x87u8",
        "script[i] == 0x33u8",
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
        "pay_to_pub_key",
        "pay_to_pub_key_ecdsa",
        "pay_to_script_hash",
        "2607c4629fe3eddad4e957247c6955358fc96e04",
        "pay_to_pub_key_script",
        "pay_to_pub_key_ecdsa_script",
        "pay_to_script_hash_script",
        "0x20",
        "0xac",
        "0x21",
        "0xab",
        "0xaa",
        "0x87",
        "0x11",
        "0x22",
        "0x33",
        "does not hash",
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
    print("PASS independent script pay-to")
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
