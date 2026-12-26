"""Independent oracle for 20-byte subnetwork id hex.

Encoding is lowercase. Decoding accepts either case and requires 40 hex
characters. Python checks binascii against the reserved ids. No network.
"""
import binascii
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
    "bk-subnethex-vcenv.json",
    "bk-subnethex-vcenv-dump.py",
    "bk-subnethex-vcenv.cmd",
)


def to_hex(blob):
    if len(blob) != 20:
        return None
    return binascii.hexlify(blob)


def from_hex(text):
    if len(text) != 40:
        return None
    try:
        return binascii.unhexlify(text)
    except binascii.Error:
        return None


def prove():
    passed = 0
    native = bytes(20)
    coinbase = bytes([1]) + bytes(19)
    registry = bytes([2]) + bytes(19)
    mixed = bytes([0xAB, 0xCD]) + bytes(18)
    if to_hex(native) != b"0" * 40:
        raise SystemExit("native hex diverged")
    passed += 1
    if to_hex(coinbase) != b"01" + b"0" * 38:
        raise SystemExit("coinbase hex diverged")
    passed += 1
    if to_hex(registry) != b"02" + b"0" * 38:
        raise SystemExit("registry hex diverged")
    passed += 1
    if to_hex(mixed) != b"abcd" + b"0" * 36:
        raise SystemExit("mixed hex diverged")
    passed += 1
    if from_hex(b"ABCD" + b"0" * 36) != mixed:
        raise SystemExit("uppercase hex diverged")
    passed += 1
    if from_hex(b"abCD" + b"0" * 36) != mixed:
        raise SystemExit("mixed-case hex diverged")
    passed += 1
    if from_hex(to_hex(mixed)) != mixed:
        raise SystemExit("round trip diverged")
    passed += 1
    if from_hex(b"g" + b"0" * 39) is not None or from_hex(b"0" * 39) is not None:
        raise SystemExit("bad hex was accepted")
    passed += 1
    if from_hex(b"0" * 41) is not None or from_hex(b"") is not None:
        raise SystemExit("wrong hex length was accepted")
    passed += 1
    if to_hex(bytes(19)) is not None or to_hex(bytes(21)) is not None:
        raise SystemExit("wrong id length was encoded")
    passed += 1
    for value in range(256):
        blob = bytes([value]) + bytes(19)
        encoded = to_hex(blob)
        if encoded != binascii.hexlify(blob) or from_hex(encoded) != blob:
            raise SystemExit("first-byte sweep diverged at %s" % value)
        if from_hex(encoded.upper()) != blob:
            raise SystemExit("uppercase sweep diverged at %s" % value)
    passed += 256
    source = (HERE / "id_hex.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn subnetwork_id_to_hex(id: [u8]) -> Option<Vec<u8>>",
        "pub fn subnetwork_id_from_hex(text: [u8]) -> Option<Vec<u8>>",
        "id.len() != 20",
        "text.len() != 40",
        "c - 48u8",
        "c - 87u8",
        "c - 55u8",
        "87u8 + n",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("id_hex.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("id_hex.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    for banned in ("dstack", "secp", "sign"):
        if banned in source:
            raise SystemExit("id_hex.blood contains %s" % banned)
    for token in (
        "native_hex.len() == 40",
        "native_hex[0] == 48",
        "coin_hex[1] == 49",
        "reg_hex[1] == 50",
        "decoded[0] == 0xab",
        "decoded[1] == 0xcd",
        "lower[0] == 97",
        "bad[0] = 103",
        "subnetwork_id_from_hex(bad) == .None",
        "subnetwork_id_from_hex(empty) == .None",
        "subnetwork_id_to_hex(Vec.filled(19, 0u8)) == .None",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    if "not a script engine" not in readme or "not a signer" not in readme:
        raise SystemExit("readme missing the scope limit")
    for pin in ("40", "01", "02", "0xab", "A-F"):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent subnetwork id hex")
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
