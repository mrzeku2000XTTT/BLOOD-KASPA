"""Independent oracle for TransactionOutput Borsh bytes.

Value is a little-endian u64. ScriptPublicKey is a little-endian u16 version,
a little-endian u32 script length, and the script bytes. Tag 0 ends the body.
Tag 1 is followed by a little-endian u16 index and 32 id bytes. Python checks
struct.pack. No network.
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
    "bk-txout-vcenv.json",
    "bk-txout-vcenv-dump.py",
    "bk-txout-vcenv.cmd",
)


def encode(value, version, script, covenant):
    if len(script) > 0xFFFFFFFF:
        return None
    body = struct.pack("<QHI", value, version, len(script)) + bytes(script)
    if covenant is None:
        return body + bytes([0])
    index, ident = covenant
    if len(ident) != 32:
        return None
    return body + bytes([1]) + struct.pack("<H", index) + bytes(ident)


def decode(blob):
    if len(blob) < 15:
        return None
    value, version, n = struct.unpack_from("<QHI", blob, 0)
    if n > len(blob) - 15:
        return None
    tag_at = 14 + n
    script = blob[14:tag_at]
    tag = blob[tag_at]
    if tag == 0:
        if len(blob) != tag_at + 1:
            return None
        return value, version, script, None
    if tag == 1:
        if len(blob) != tag_at + 35:
            return None
        index = struct.unpack_from("<H", blob, tag_at + 1)[0]
        ident = blob[tag_at + 3:tag_at + 35]
        return value, version, script, (index, ident)
    return None


def prove():
    passed = 0
    empty = encode(0, 0, b"", None)
    if empty != bytes(15):
        raise SystemExit("empty output diverged")
    passed += 1
    one = encode(1, 0, b"", None)
    if one[0] != 1 or one[1:] != bytes(14):
        raise SystemExit("value 1 diverged")
    passed += 1
    wide = encode(256, 0, b"", None)
    if wide[0] != 0 or wide[1] != 1 or wide[2:] != bytes(13):
        raise SystemExit("value 256 diverged")
    passed += 1
    twenty = bytes([32]) * 20
    body = encode(0, 12, twenty, None)
    if body[8:14] != bytes([12, 0, 20, 0, 0, 0]) or body[14:34] != twenty or body[34] != 0 or len(body) != 35:
        raise SystemExit("version 12 bytes diverged")
    passed += 1
    single = encode(7, 55455, bytes([0xAB]), None)
    if single != bytes([7, 0, 0, 0, 0, 0, 0, 0, 0x9F, 0xD8, 1, 0, 0, 0, 0xAB, 0]):
        raise SystemExit("version 55455 bytes diverged")
    passed += 1
    ident = bytes([0x11]) * 32
    bound = encode(0, 0, b"", (1, ident))
    if bound[:15] != bytes(14) + bytes([1]) or bound[15:17] != bytes([1, 0]) or bound[17:] != ident or len(bound) != 49:
        raise SystemExit("covenant bytes diverged")
    passed += 1
    mid = encode(0, 0, b"", (256, bytes(32)))
    if mid[15:17] != bytes([0, 1]):
        raise SystemExit("index 256 diverged")
    passed += 1
    top = encode(0, 0, b"", (65535, bytes(32)))
    if top[15:17] != bytes([0xFF, 0xFF]):
        raise SystemExit("index 65535 diverged")
    passed += 1
    if encode(0, 0, b"", (0, bytes(31))) is not None or encode(0, 0, b"", (0, bytes(33))) is not None:
        raise SystemExit("wrong id length was accepted")
    passed += 1
    if decode(empty) != (0, 0, b"", None) or decode(single) != (7, 55455, bytes([0xAB]), None):
        raise SystemExit("round trip diverged")
    passed += 1
    if decode(bound) != (0, 0, b"", (1, ident)) or decode(mid)[3][0] != 256:
        raise SystemExit("covenant round trip diverged")
    passed += 1
    if decode(bytes(14)) is not None or decode(bytes(16)) is not None:
        raise SystemExit("short or trailing body was accepted")
    passed += 1
    marked = bytes(14) + bytes([2])
    cut = bytes(14) + bytes([1])
    if decode(marked) is not None or decode(cut) is not None:
        raise SystemExit("bad tag was accepted")
    passed += 1
    if struct.pack("<H", 55455) != bytes([0x9F, 0xD8]) or struct.pack("<H", 256) != bytes([0, 1]):
        raise SystemExit("endian diverged")
    passed += 1
    source = (HERE / "output.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn transaction_output_bytes(value: u64, version: u16, script: [u8]) -> Option<Vec<u8>>",
        "pub fn transaction_output_with_covenant_bytes(value: u64, version: u16, script: [u8], input_index: u16, id: [u8]) -> Option<Vec<u8>>",
        "pub fn transaction_output_value(encoded: [u8]) -> Option<u64>",
        "pub fn transaction_output_version(encoded: [u8]) -> Option<u16>",
        "pub fn transaction_output_script(encoded: [u8]) -> Option<Vec<u8>>",
        "pub fn transaction_output_covenant_tag(encoded: [u8]) -> Option<u8>",
        "pub fn transaction_output_covenant_index(encoded: [u8]) -> Option<u16>",
        "pub fn transaction_output_covenant_id(encoded: [u8]) -> Option<Vec<u8>>",
        "script.len() > 4294967295",
        "id.len() != 32",
        "encoded.len() < 15",
        "encoded.len() != tag_at + 35",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("output.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("output.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    for banned in ("dstack", "secp", "sign"):
        if banned in source:
            raise SystemExit("output.blood contains %s" % banned)
    for token in (
        "transaction_output_bytes(0, 0, empty)",
        "encoded.len() == 15",
        "encoded[0] == 0",
        "encoded[14] == 0",
        "one[0] == 1",
        "wide[1] == 1",
        "transaction_output_bytes(0, 12, script)",
        "body[8] == 12",
        "body[10] == 20",
        "body[14] == 32",
        "body[34] == 0",
        "version == 12",
        "back.len() == 20",
        "transaction_output_bytes(7, 55455, script)",
        "encoded[8] == 0x9f",
        "encoded[9] == 0xd8",
        "encoded[14] == 0xab",
        "version == 55455",
        "transaction_output_with_covenant_bytes(0, 0, empty, 1, id)",
        "bound.len() == 49",
        "bound[14] == 1",
        "bound[15] == 1",
        "bound[16] == 0",
        "bound[17] == 0x11",
        "mid[15] == 0",
        "mid[16] == 1",
        "top[15] == 0xff",
        "top[16] == 0xff",
        "transaction_output_with_covenant_bytes(0, 0, empty, 0, short_id) == .None",
        "transaction_output_value(short) == .None",
        "transaction_output_covenant_tag(marked) == .None",
        "transaction_output_covenant_index(zeros) == .None",
        "transaction_output_covenant_tag(cut) == .None",
        "assert tag == 0",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    if "not a script engine" not in readme or "not a signer" not in readme:
        raise SystemExit("readme missing the scope limit")
    for pin in ("55455", "9f", "15 zero", "00 01", "4294967295"):
        if pin not in readme and pin not in source and pin not in tests:
            raise SystemExit("missing pin %s" % pin)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent transaction output")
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
