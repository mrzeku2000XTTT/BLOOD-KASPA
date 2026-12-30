"""Independent oracle for TransactionInput Borsh bytes.

The id is 32 bytes. The index is a little-endian u32. The script is a
little-endian u32 length and then the script bytes. The sequence is a
little-endian u64. Tag 0 is one count byte. Tag 1 is a little-endian u16
budget. Python checks struct.pack. No network.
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
    "bk-txin-vcenv.json",
    "bk-txin-vcenv-dump.py",
    "bk-txin-vcenv.cmd",
)


def encode_input(tx_id, index, script, sequence, commit):
    if len(tx_id) != 32 or len(script) > 0xFFFFFFFF:
        return None
    tag, value = commit
    head = bytes(tx_id) + struct.pack("<I", index) + struct.pack("<I", len(script)) + bytes(script) + struct.pack("<Q", sequence)
    if tag == 0:
        if value > 0xFF:
            return None
        return head + bytes([0, value])
    if tag == 1:
        if value > 0xFFFF:
            return None
        return head + bytes([1]) + struct.pack("<H", value)
    return None


def decode_input(blob):
    if len(blob) < 50:
        return None
    tx_id = blob[:32]
    index, n = struct.unpack_from("<II", blob, 32)
    if len(blob) < 49 + n:
        return None
    script = blob[40:40 + n]
    sequence = struct.unpack_from("<Q", blob, 40 + n)[0]
    tag_at = 48 + n
    tag = blob[tag_at]
    if tag == 0 and len(blob) == tag_at + 2:
        return tx_id, index, script, sequence, (0, blob[tag_at + 1])
    if tag == 1 and len(blob) == tag_at + 3:
        budget = struct.unpack_from("<H", blob, tag_at + 1)[0]
        return tx_id, index, script, sequence, (1, budget)
    return None


def prove():
    passed = 0
    zeros = bytes(32)
    empty = encode_input(zeros, 0, b"", 0, (0, 0))
    if empty != bytes(50):
        raise SystemExit("empty input diverged")
    passed += 1
    wide = encode_input(zeros, 256, b"", 256, (0, 7))
    if wide[32:36] != bytes([0, 1, 0, 0]) or wide[40:48] != bytes([0, 1, 0, 0, 0, 0, 0, 0]) or wide[48:] != bytes([0, 7]):
        raise SystemExit("index 256 diverged")
    passed += 1
    one = encode_input(bytes([0x11]) * 32, 1, bytes([0xAB]), 1, (1, 256))
    if len(one) != 52 or one[40] != 0xAB or one[49:] != bytes([1, 0, 1]):
        raise SystemExit("budget bytes diverged")
    passed += 1
    top = encode_input(zeros, 0, b"", 0, (1, 65535))
    if top[48:] != bytes([1, 0xFF, 0xFF]) or len(top) != 51:
        raise SystemExit("budget 65535 diverged")
    passed += 1
    if encode_input(bytes(31), 0, b"", 0, (0, 0)) is not None or encode_input(bytes(33), 0, b"", 0, (1, 0)) is not None:
        raise SystemExit("wrong id length was accepted")
    passed += 1
    if decode_input(empty) != (zeros, 0, b"", 0, (0, 0)) or decode_input(one)[2] != bytes([0xAB]) or decode_input(top)[4] != (1, 65535):
        raise SystemExit("round trip diverged")
    passed += 1
    if decode_input(bytes(49)) is not None or decode_input(bytes(51)) is not None:
        raise SystemExit("short or trailing body was accepted")
    passed += 1
    marked = bytearray(bytes(50))
    marked[48] = 2
    if decode_input(marked) is not None:
        raise SystemExit("bad tag was accepted")
    passed += 1
    if struct.pack("<I", 256) != bytes([0, 1, 0, 0]) or struct.pack("<H", 65535) != bytes([0xFF, 0xFF]):
        raise SystemExit("endian diverged")
    passed += 1
    source = (HERE / "input.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn transaction_input_count_bytes(id: [u8], index: u32, script: [u8], sequence: u64, count: u8) -> Option<Vec<u8>>",
        "pub fn transaction_input_budget_bytes(id: [u8], index: u32, script: [u8], sequence: u64, budget: u16) -> Option<Vec<u8>>",
        "pub fn transaction_input_id(encoded: [u8]) -> Option<Vec<u8>>",
        "pub fn transaction_input_index(encoded: [u8]) -> Option<u32>",
        "pub fn transaction_input_script(encoded: [u8]) -> Option<Vec<u8>>",
        "pub fn transaction_input_sequence(encoded: [u8]) -> Option<u64>",
        "pub fn transaction_input_commit_tag(encoded: [u8]) -> Option<u8>",
        "pub fn transaction_input_count(encoded: [u8]) -> Option<u8>",
        "pub fn transaction_input_budget(encoded: [u8]) -> Option<u16>",
        "id.len() != 32",
        "script.len() > 4294967295",
        "encoded.len() < 50",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("input.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("input.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    for banned in ("dstack", "secp", "sign"):
        if banned in source:
            raise SystemExit("input.blood contains %s" % banned)
    for token in (
        "transaction_input_count_bytes(id, 0, script, 0, 0)",
        "encoded.len() == 50",
        "encoded[48] == 0",
        "encoded[49] == 0",
        "transaction_input_count_bytes(id, 256, script, 256, 7)",
        "encoded[33] == 1",
        "encoded[41] == 1",
        "encoded[49] == 7",
        "index == 256",
        "sequence == 256",
        "count == 7",
        "transaction_input_budget_bytes(id, 1, script, 1, 256)",
        "encoded.len() == 52",
        "encoded[40] == 0xab",
        "encoded[51] == 1",
        "budget == 256",
        "transaction_input_count(encoded) == .None",
        "top[49] == 0xff",
        "top[50] == 0xff",
        "top_budget == 65535",
        "transaction_input_count_bytes(short_id, 0, script, 0, 0) == .None",
        "transaction_input_id(short) == .None",
        "transaction_input_commit_tag(marked) == .None",
        "transaction_input_budget(cut) == .None",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    if "not a script engine" not in readme or "not a signer" not in readme:
        raise SystemExit("readme missing the scope limit")
    for pin in ("50 zero", "00 01", "65535", "4294967295"):
        if pin not in readme and pin not in source and pin not in tests:
            raise SystemExit("missing pin %s" % pin)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent transaction input")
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
