"""Independent oracle for the 36-byte transaction outpoint.

Python checks the pinned tails with int.to_bytes(4, "little"). No network.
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
    "bk-txout-vcenv.json",
    "bk-txout-vcenv-dump.py",
    "bk-txout-vcenv.cmd",
)
PIN_ID = bytes.fromhex(
    "165e38e8b3914595d9c641f3b8eec2f34611896b821a683b7a4edefe2c000000"
)


def le4(index):
    return int.to_bytes(index, 4, "little")


def encode(tx_id, index):
    if len(tx_id) != 32:
        return None
    return tx_id + le4(index)


def read_id(encoded):
    if len(encoded) != 36:
        return None
    return encoded[:32]


def read_index(encoded):
    if len(encoded) != 36:
        return None
    return int.from_bytes(encoded[32:36], "little")


def prove():
    passed = 0
    if len(PIN_ID) != 32:
        raise SystemExit("pinned id is not 32 bytes")
    passed += 1
    empty = encode(bytes(32), 0)
    if empty != bytes(36) or empty[32:] != le4(0) or read_index(empty) != 0 or read_id(empty) != bytes(32):
        raise SystemExit("empty outpoint diverged")
    passed += 1
    maxed = encode(bytes([0xFF]) * 32, 4294967295)
    if maxed != bytes([0xFF]) * 36 or maxed[32:] != le4(4294967295) or read_index(maxed) != 4294967295:
        raise SystemExit("max outpoint diverged")
    passed += 1
    pinned = encode(PIN_ID, 4294967290)
    if pinned[:32] != PIN_ID or pinned[32:] != le4(4294967290) or pinned[32:] != bytes.fromhex("faffffff"):
        raise SystemExit("pinned outpoint diverged")
    if read_id(pinned) != PIN_ID or read_index(pinned) != 4294967290:
        raise SystemExit("pinned readers diverged")
    passed += 1
    if encode(PIN_ID, 1)[32:] != le4(1) or le4(1) != bytes.fromhex("01000000"):
        raise SystemExit("index 1 tail diverged")
    passed += 1
    if encode(PIN_ID, 256)[32:] != le4(256) or le4(256) != bytes.fromhex("00010000"):
        raise SystemExit("index 256 tail diverged")
    passed += 1
    if encode(bytes(31), 0) is not None or encode(bytes(33), 0) is not None:
        raise SystemExit("id length was accepted")
    passed += 1
    if read_id(bytes(35)) is not None or read_id(bytes(37)) is not None:
        raise SystemExit("id reader accepted a bad length")
    if read_index(bytes(35)) is not None or read_index(bytes(37)) is not None:
        raise SystemExit("index reader accepted a bad length")
    passed += 1
    source = (HERE / "outpoint.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn outpoint_bytes(id: [u8], index: u32) -> Option<Vec<u8>>",
        "pub fn outpoint_id(encoded: [u8]) -> Option<Vec<u8>>",
        "pub fn outpoint_index(encoded: [u8]) -> Option<u32>",
        "id.len() != 32",
        "encoded.len() != 36",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("outpoint.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("outpoint.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    for banned in ("dstack", "secp", "sign"):
        if banned in source:
            raise SystemExit("outpoint.blood contains %s" % banned)
    for token in (
        "outpoint_bytes(zeros, 0u32)",
        "empty_index == 0u32",
        "outpoint_bytes(ones, 4294967295u32)",
        "max_index == 4294967295u32",
        "outpoint_bytes(id, 4294967290u32)",
        "encoded[32] == 0xfau8",
        "encoded[35] == 0xffu8",
        "index == 4294967290u32",
        "one[32] == 0x01u8",
        "one[35] == 0x00u8",
        "wide[33] == 0x01u8",
        "wide_index == 256u32",
        "outpoint_bytes(short, 0u32) == .None",
        "outpoint_bytes(long, 1u32) == .None",
        "outpoint_id(bad_short) == .None",
        "outpoint_id(bad_long) == .None",
        "outpoint_index(bad_short) == .None",
        "outpoint_index(bad_long) == .None",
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
    for pin in ("36", "4294967295", "4294967290", "fa ff ff ff", "01 00 00 00", "00 01 00 00", "31", "33", "35", "37"):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent transaction outpoint")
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
