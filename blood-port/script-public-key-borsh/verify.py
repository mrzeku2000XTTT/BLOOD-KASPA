"""Independent oracle for ScriptPublicKey Borsh bytes.

Version is a little-endian u16. The script is a little-endian u32 length
followed by that many bytes. Python checks struct.pack. No network.
"""
import hashlib
import os
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
VCVARS = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
CLANG = r"C:\Program Files\LLVM\bin\clang.exe"
SCRATCH = (
    "bk-spkborsh-vcenv.json",
    "bk-spkborsh-vcenv-dump.py",
    "bk-spkborsh-vcenv.cmd",
)


def encode(version, script):
    if len(script) > 0xFFFFFFFF:
        return None
    return struct.pack("<HI", version, len(script)) + bytes(script)


def decode(blob):
    if len(blob) < 6:
        return None
    version, n = struct.unpack_from("<HI", blob)
    if n != len(blob) - 6:
        return None
    return version, blob[6:]


def prove():
    passed = 0
    twenty = bytes([32]) * 20
    wide = bytes([11]) * 200
    first = encode(12, twenty)
    second = encode(55455, wide)
    empty = encode(0, b"")
    single = encode(1, bytes([0xAB]))
    if first != bytes([0x0C, 0x00, 20, 0, 0, 0]) + twenty:
        raise SystemExit("version 12 bytes diverged")
    passed += 1
    if second[:6] != bytes([0x9F, 0xD8, 0xC8, 0, 0, 0]) or second[6:] != wide or len(second) != 206:
        raise SystemExit("version 55455 bytes diverged")
    passed += 1
    if empty != bytes(6):
        raise SystemExit("empty script bytes diverged")
    passed += 1
    if single != bytes([1, 0, 1, 0, 0, 0, 0xAB]):
        raise SystemExit("one byte script diverged")
    passed += 1
    if decode(first) != (12, twenty) or decode(second) != (55455, wide):
        raise SystemExit("round trip diverged")
    passed += 1
    if decode(empty) != (0, b"") or decode(single) != (1, bytes([0xAB])):
        raise SystemExit("small round trip diverged")
    passed += 1
    if decode(bytes(5)) is not None or decode(bytes([0, 0, 1, 0, 0, 0])) is not None:
        raise SystemExit("short body was accepted")
    passed += 1
    if decode(bytes(7)) is not None:
        raise SystemExit("trailing byte was accepted")
    passed += 1
    if struct.pack("<H", 55455) != bytes([0x9F, 0xD8]):
        raise SystemExit("version 55455 endian diverged")
    passed += 1
    source = (HERE / "spk.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn script_public_key_borsh_bytes(version: u16, script: [u8]) -> Option<Vec<u8>>",
        "pub fn script_public_key_borsh_version(encoded: [u8]) -> Option<u16>",
        "pub fn script_public_key_borsh_script(encoded: [u8]) -> Option<Vec<u8>>",
        "script.len() > 4294967295",
        "encoded.len() < 6",
        "n != encoded.len() - 6",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("spk.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("spk.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    for banned in ("dstack", "secp", "sign"):
        if banned in source:
            raise SystemExit("spk.blood contains %s" % banned)
    for token in (
        "script_public_key_borsh_bytes(12, script)",
        "encoded[0] == 12",
        "encoded[2] == 20",
        "version == 12",
        "back[19] == 32",
        "script_public_key_borsh_bytes(55455, script)",
        "encoded[0] == 0x9f",
        "encoded[1] == 0xd8",
        "encoded[2] == 0xc8",
        "version == 55455",
        "back.len() == 200",
        "encoded.len() == 6",
        "single[6] == 0xab",
        "script_public_key_borsh_version(short) == .None",
        "script_public_key_borsh_script(claimed) == .None",
        "script_public_key_borsh_version(extra) == .None",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    if "not a script engine" not in readme or "not a signer" not in readme:
        raise SystemExit("readme missing the scope limit")
    for pin in ("55455", "9f d8", "0c 00", "4294967295"):
        if pin not in readme and pin not in source:
            raise SystemExit("missing pin %s" % pin)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent script public key borsh")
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
