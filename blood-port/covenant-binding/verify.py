"""Independent oracle for CovenantBinding borsh bytes.

Python checks the pins with int.to_bytes(2, "little"). No network.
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
    "bk-covbind-vcenv.json",
    "bk-covbind-vcenv-dump.py",
    "bk-covbind-vcenv.cmd",
)


def encode(index, ident):
    if len(ident) != 32:
        return None
    return int(index).to_bytes(2, "little") + bytes(ident)


def index_of(encoded):
    if len(encoded) != 34:
        return None
    return int.from_bytes(encoded[0:2], "little")


def id_of(encoded):
    if len(encoded) != 34:
        return None
    return encoded[2:34]


def prove():
    passed = 0
    zeros = bytes(32)
    zero = encode(0, zeros)
    if zero != bytes(34) or int(0).to_bytes(2, "little") != b"\x00\x00":
        raise SystemExit("index 0 zero id diverged")
    passed += 1
    if index_of(zero) != 0 or id_of(zero) != zeros:
        raise SystemExit("index 0 readers diverged")
    passed += 1
    ones = bytes([0x11]) * 32
    one = encode(1, ones)
    if one[:2] != int(1).to_bytes(2, "little") or one[:2] != b"\x01\x00":
        raise SystemExit("index 1 prefix diverged")
    passed += 1
    if len(one) != 34 or one[2:] != ones or index_of(one) != 1 or id_of(one) != ones:
        raise SystemExit("index 1 id diverged")
    passed += 1
    ramp = bytes(range(32))
    wide = encode(256, ramp)
    if wide[:2] != int(256).to_bytes(2, "little") or wide[:2] != b"\x00\x01":
        raise SystemExit("index 256 prefix diverged")
    passed += 1
    if wide[2:] != ramp or index_of(wide) != 256 or id_of(wide) != ramp:
        raise SystemExit("index 256 id diverged")
    passed += 1
    top = encode(65535, ones)
    if top[:2] != int(65535).to_bytes(2, "little") or top[:2] != b"\xff\xff":
        raise SystemExit("index 65535 prefix diverged")
    passed += 1
    if top[2] != 0x11 or index_of(top) != 65535 or id_of(top) != ones:
        raise SystemExit("index 65535 id diverged")
    passed += 1
    if encode(0, bytes(31)) is not None or encode(1, bytes(33)) is not None:
        raise SystemExit("id length 31 or 33 was accepted")
    passed += 1
    if encode(0, b"") is not None or encode(7, bytes(32) + b"\x00") is not None:
        raise SystemExit("empty or length 33 id was accepted")
    passed += 1
    if index_of(bytes(33)) is not None or id_of(bytes(33)) is not None:
        raise SystemExit("encoded length 33 was accepted")
    passed += 1
    if index_of(bytes(35)) is not None or id_of(bytes([0xFF]) * 35) is not None:
        raise SystemExit("encoded length 35 was accepted")
    passed += 1
    if index_of(b"") is not None or id_of(b"") is not None:
        raise SystemExit("empty encoding was accepted")
    passed += 1
    for index in (0, 1, 255, 256, 257, 49374, 65535):
        for ident in (zeros, ones, ramp, bytes([0xFF]) * 32):
            encoded = encode(index, ident)
            if encoded is None or len(encoded) != 34:
                raise SystemExit("round trip length diverged")
            if encoded[:2] != int(index).to_bytes(2, "little"):
                raise SystemExit("round trip prefix diverged")
            if index_of(encoded) != index or id_of(encoded) != ident:
                raise SystemExit("round trip readers diverged")
            passed += 1
    source = (HERE / "covenant_binding.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn covenant_binding_bytes(input_index: u16, id: [u8]) -> Option<Vec<u8>>",
        "pub fn covenant_binding_index(encoded: [u8]) -> Option<u16>",
        "pub fn covenant_binding_id(encoded: [u8]) -> Option<Vec<u8>>",
        "id.len() != 32",
        "encoded.len() != 34",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("covenant_binding.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("covenant_binding.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    if "sign" in source:
        raise SystemExit("covenant_binding.blood contains sign")
    for banned in ("blake2b", "blake3", "std.hash", "std.crypto"):
        if banned in source:
            raise SystemExit("covenant_binding.blood contains %s" % banned)
    for token in (
        "covenant_binding_bytes(0u16, id)",
        "encoded.len() == 34",
        "encoded[i] == 0u8",
        "index == 0u16",
        "back.len() == 32",
        "back[j] == 0u8",
        "covenant_binding_bytes(1u16, ones)",
        "one[0] == 1u8",
        "one[1] == 0u8",
        "one[2] == 0x11u8",
        "one_index == 1u16",
        "one_id[0] == 0x11u8",
        "one_id[31] == 0x11u8",
        "covenant_binding_bytes(256u16, ramp)",
        "wide[0] == 0u8",
        "wide[1] == 1u8",
        "wide_index == 256u16",
        "wide_id[31] == 31u8",
        "covenant_binding_bytes(65535u16, ones)",
        "top[0] == 255u8",
        "top[1] == 255u8",
        "top[2] == 0x11u8",
        "top_index == 65535u16",
        "covenant_binding_bytes(0u16, short) == .None",
        "covenant_binding_bytes(1u16, long) == .None",
        "covenant_binding_bytes(0u16, empty) == .None",
        "covenant_binding_index(enc33) == .None",
        "covenant_binding_id(enc33) == .None",
        "covenant_binding_index(enc35) == .None",
        "covenant_binding_id(enc35) == .None",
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
    for pin in ("01 00", "00 01", "ff ff", "31", "33", "34", "35", "256", "65535", "0x11"):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent covenant binding")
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
