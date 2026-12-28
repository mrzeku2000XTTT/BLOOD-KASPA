"""Independent oracle for standard script payload bytes.

standard_script_payload returns the payload bytes inside
extract_script_pub_key_address in crypto/txscript/src/standard.rs at
2607c4629fe3eddad4e957247c6955358fc96e04. Version other than 0 is none.
A pubkey script is length 34, byte 0 is 0x20, and byte 33 is 0xac. The
payload is the 32 bytes at indexes 1 through 32. An ECDSA pubkey script
is length 35, byte 0 is 0x21, and byte 34 is 0xab. The payload is the 33
bytes at indexes 1 through 33. A script-hash script is length 35, byte 0
is 0xaa, byte 1 is 0x20, and byte 34 is 0x87. The payload is the 32 bytes
at indexes 2 through 33. Any other shape is none. It does not hash the
script and does not build an address. No network.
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
    "bk-stdpayload-vcenv.json",
    "bk-stdpayload-vcenv-dump.py",
    "bk-stdpayload-vcenv.cmd",
)


def standard_script_payload(version, script):
    if version != 0:
        return None
    n = len(script)
    if n == 34 and script[0] == 0x20 and script[33] == 0xAC:
        return script[1:33]
    if n == 35 and script[0] == 0x21 and script[34] == 0xAB:
        return script[1:34]
    if n == 35 and script[0] == 0xAA and script[1] == 0x20 and script[34] == 0x87:
        return script[2:34]
    return None


def wrap(head, payload, tail):
    return head + payload + bytes([tail])


def prove():
    passed = 0
    pub_payload = bytes([0x11]) * 32
    pub_script = wrap(bytes([0x20]), pub_payload, 0xAC)
    if standard_script_payload(0, pub_script) != pub_payload:
        raise SystemExit("pubkey payload pin diverged")
    passed += 1
    ecdsa_payload = bytes([0x22]) * 33
    ecdsa_script = wrap(bytes([0x21]), ecdsa_payload, 0xAB)
    if standard_script_payload(0, ecdsa_script) != ecdsa_payload:
        raise SystemExit("ecdsa payload pin diverged")
    passed += 1
    hash_payload = bytes([0x33]) * 32
    hash_script = wrap(bytes([0xAA, 0x20]), hash_payload, 0x87)
    if standard_script_payload(0, hash_script) != hash_payload:
        raise SystemExit("script-hash payload pin diverged")
    passed += 1
    if standard_script_payload(1, pub_script) is not None:
        raise SystemExit("version 1 was accepted")
    passed += 1
    if standard_script_payload(0, b"") is not None:
        raise SystemExit("empty script was accepted")
    passed += 1
    changed = wrap(bytes([0x20]), pub_payload, 0xAD)
    if standard_script_payload(0, changed) is not None:
        raise SystemExit("changed last byte was accepted")
    passed += 1
    if standard_script_payload(0, pub_payload) is not None:
        raise SystemExit("bare payload was accepted")
    passed += 1
    if hashlib.blake2b(pub_script, digest_size=32).digest() == pub_payload:
        raise SystemExit("payload collided with a digest of the script")
    passed += 1
    short = wrap(bytes([0x20]), bytes([0x11]) * 31, 0xAC)
    if standard_script_payload(0, short) is not None:
        raise SystemExit("short pubkey script was accepted")
    passed += 1
    ecdsa_changed = wrap(bytes([0x21]), ecdsa_payload, 0xAC)
    if standard_script_payload(0, ecdsa_changed) is not None:
        raise SystemExit("changed ecdsa tail was accepted")
    passed += 1
    hash_changed = wrap(bytes([0xAA, 0x21]), hash_payload, 0x87)
    if standard_script_payload(0, hash_changed) is not None:
        raise SystemExit("changed script-hash marker was accepted")
    passed += 1
    source = (HERE / "payload.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    if "sign" in source.lower():
        raise SystemExit("library source contains sign")
    passed += 1
    for banned in ("script_class", "let mut", "bech32"):
        if banned in source or banned in tests:
            raise SystemExit("package contains %s" % banned)
        passed += 1
    if source.count("pub fn") != 3:
        raise SystemExit("unexpected public function count")
    passed += 1
    for token in (
        "pub fn standard_script_payload(version: u16, script: [u8]) -> Option<Vec<u8>>",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
        "if version != 0",
        "n == 34 && script[0] == 0x20 && script[33] == 0xac",
        "script[1..33].to_vec()",
        "n == 35 && script[0] == 0x21 && script[34] == 0xab",
        "script[1..34].to_vec()",
        "n == 35 && script[0] == 0xaa && script[1] == 0x20 && script[34] == 0x87",
        "script[2..34].to_vec()",
        "return .None",
        "return .Some(payload)",
        "2607c4629fe3eddad4e957247c6955358fc96e04",
        "does not hash",
    ):
        if token not in source:
            raise SystemExit("payload.blood missing %s" % token)
        passed += 1
    if source.count("//") != 1:
        raise SystemExit("payload.blood comment count is not 1")
    passed += 1
    for token in (
        "standard_script_payload(0, pub_script)",
        "same_bytes(pub_got, pub_payload)",
        "Vec.filled(32, 0x11u8)",
        "wrap([0x20], pub_payload, 0xacu8)",
        "standard_script_payload(0, ecdsa_script)",
        "same_bytes(ecdsa_got, ecdsa_payload)",
        "Vec.filled(33, 0x22u8)",
        "wrap([0x21], ecdsa_payload, 0xabu8)",
        "standard_script_payload(0, hash_script)",
        "same_bytes(hash_got, hash_payload)",
        "Vec.filled(32, 0x33u8)",
        "wrap([0xaa, 0x20], hash_payload, 0x87u8)",
        "standard_script_payload(0, empty) == .None",
        "standard_script_payload(1, pub_script) == .None",
        "wrap([0x20], pub_payload, 0xadu8)",
        "standard_script_payload(0, changed) == .None",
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
        "extract_script_pub_key_address",
        "2607c4629fe3eddad4e957247c6955358fc96e04",
        "standard_script_payload",
        "does not hash",
        "does not build an address",
        "0x20",
        "0xac",
        "0x21",
        "0xab",
        "0xaa",
        "0x87",
        "0x11",
        "0x22",
        "0x33",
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
    print("PASS independent standard script payload")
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
