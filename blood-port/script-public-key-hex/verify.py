"""Independent oracle for ScriptPublicKey human-readable hex.

Python checks the pins with binascii and int.to_bytes(2, "big"). No network.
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
    "bk-spkhex-vcenv.json",
    "bk-spkhex-vcenv-dump.py",
    "bk-spkhex-vcenv.cmd",
)
OFFICIAL = "c0de000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f202122"
OFFICIAL_SCRIPT = bytes(range(35))


def encode(version, script):
    raw = int(version).to_bytes(2, "big") + bytes(script)
    return binascii.hexlify(raw)


def decode(text):
    if len(text) < 4 or len(text) % 2 != 0:
        return None
    try:
        return binascii.unhexlify(text)
    except binascii.Error:
        return None


def prove():
    passed = 0
    version = (49374).to_bytes(2, "big")
    if version != b"\xc0\xde":
        raise SystemExit("version 49374 is not c0 de")
    passed += 1
    official = encode(49374, OFFICIAL_SCRIPT)
    if official != OFFICIAL.encode("ascii"):
        raise SystemExit("official text diverged")
    passed += 1
    if decode(official) != version + OFFICIAL_SCRIPT:
        raise SystemExit("official decode diverged")
    passed += 1
    for index, byte in enumerate(official):
        if byte != OFFICIAL.encode("ascii")[index]:
            raise SystemExit("official character diverged")
        passed += 1
    for index, byte in enumerate(version + OFFICIAL_SCRIPT):
        if decode(official)[index] != byte:
            raise SystemExit("official byte diverged")
        passed += 1
    if encode(0, b"") != b"0000" or decode(b"0000") != b"\x00\x00":
        raise SystemExit("version 0 empty diverged")
    passed += 1
    if encode(1, b"") != b"0001" or decode(b"0001") != (1).to_bytes(2, "big"):
        raise SystemExit("version 1 empty diverged")
    passed += 1
    if encode(256, b"") != b"0100" or decode(b"0100") != (256).to_bytes(2, "big"):
        raise SystemExit("version 256 empty diverged")
    passed += 1
    if encode(65535, b"") != b"ffff" or decode(b"FFFF") != b"\xff\xff":
        raise SystemExit("version 65535 diverged")
    passed += 1
    if decode(b"00") is not None or decode(b"000") is not None or decode(b"00000") is not None:
        raise SystemExit("short or odd text was accepted")
    passed += 1
    if decode(b"") is not None or decode(b"0000000") is not None:
        raise SystemExit("empty or length 7 was accepted")
    passed += 1
    if decode(b"C0DE") != b"\xc0\xde" or decode(b"c0de") != b"\xc0\xde":
        raise SystemExit("uppercase C0DE diverged")
    passed += 1
    if encode(0, b"\xab") != b"0000ab" or decode(b"0000AB") != b"\x00\x00\xab":
        raise SystemExit("script byte ab diverged")
    passed += 1
    for bad in (b"000g", b"000G", b"00/0", b"00:0", b"00`0", b"00@0", b"0000 ", b"0000zz"):
        if decode(bad) is not None:
            raise SystemExit("bad character was accepted")
        passed += 1
    for version_value in (0, 1, 255, 256, 49374, 65535):
        for script in (b"", b"\x00", b"\xff", b"\xab", bytes(range(256))):
            text = encode(version_value, script)
            if text != text.lower() or decode(text) != int(version_value).to_bytes(2, "big") + script:
                raise SystemExit("round trip diverged")
            if decode(text.upper()) != decode(text):
                raise SystemExit("case round trip diverged")
            passed += 1
    source = (HERE / "spk_hex.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn script_public_key_to_hex(version: u16, script: [u8]) -> Vec<u8>",
        "pub fn script_public_key_from_hex(text: [u8]) -> Option<Vec<u8>>",
        "text.len() < 4",
        "text.len() % 2 != 0",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("spk_hex.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("spk_hex.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    if "sign" in source:
        raise SystemExit("spk_hex.blood contains sign")
    for banned in ("dstack", "secp"):
        if banned in source:
            raise SystemExit("spk_hex.blood contains %s" % banned)
    for token in (
        "script_public_key_to_hex(0u16, empty)",
        "zero[0] == 48u8",
        "zero[3] == 48u8",
        "zero_back.len() == 2",
        "zero_back[0] == 0u8",
        "zero_back[1] == 0u8",
        "script_public_key_to_hex(1u16, empty)",
        "one[3] == 49u8",
        "one_back[1] == 1u8",
        "script_public_key_to_hex(256u16, empty)",
        "wide[1] == 49u8",
        "wide[2] == 48u8",
        "wide_back[0] == 1u8",
        "script_public_key_from_hex(two) == .None",
        "script_public_key_from_hex(three) == .None",
        "script_public_key_from_hex(five) == .None",
        "script_public_key_from_hex(empty) == .None",
        "script_public_key_from_hex(bad_g) == .None",
        "script_public_key_to_hex(49374u16, script)",
        OFFICIAL,
        "encoded.len() == 74",
        "back[0] == 0xc0u8",
        "back[1] == 0xdeu8",
        "upper_back[0] == 0xc0u8",
        "upper_back[1] == 0xdeu8",
        "ab[4] == 97u8",
        "ab[5] == 98u8",
        "ab_back[2] == 0xabu8",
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
    for pin in ("0000", "0001", "0100", "00", "000", "00000", "49374", OFFICIAL, "C0DE", "c0 de"):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent script public key hex")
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
