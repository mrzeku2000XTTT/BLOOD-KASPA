"""Independent oracle for multisig redeem-script bytes.

Schnorr keys are 32 bytes and end with opcode 0xae. ECDSA keys are 33
bytes and end with opcode 0xa9. Python checks the pinned byte strings.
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
    "bk-multi-vcenv.json",
    "bk-multi-vcenv-dump.py",
    "bk-multi-vcenv.cmd",
)
I64_MAX = 9223372036854775807
SCRIPT_MAX = 1000000


def script_int(n):
    if n <= 16:
        if n == 0:
            return bytes([0x00])
        return bytes([0x50 + n])
    raw = []
    rest = n
    while rest:
        byte = rest & 0xFF
        rest >>= 8
        raw.append(byte)
        if rest == 0 and byte & 0x80:
            raw.append(0)
    return bytes([len(raw)]) + bytes(raw)


def script_int_len(n):
    return len(script_int(n))


def status(key_bytes, key_len, required):
    if key_bytes % key_len != 0:
        return 3
    count = key_bytes // key_len
    if count < required:
        return 1
    if count == 0:
        return 2
    if required > I64_MAX or count > I64_MAX:
        return 4
    stride = key_len + 1
    if count > ((1 << 64) - 1) // stride:
        return 4
    body = count * stride
    ints = script_int_len(required) + script_int_len(count)
    if body > ((1 << 64) - 1) - ints - 1:
        return 4
    if body + ints + 1 > SCRIPT_MAX:
        return 4
    return 0


def build(keys, key_len, opcode, required):
    if status(len(keys), key_len, required) != 0:
        return b""
    out = bytearray(script_int(required))
    count = len(keys) // key_len
    for i in range(count):
        out.append(key_len)
        out.extend(keys[i * key_len:(i + 1) * key_len])
    out.extend(script_int(count))
    out.append(opcode)
    return bytes(out)


def prove():
    passed = 0
    expected_ints = {
        0: bytes([0x00]),
        1: bytes([0x51]),
        16: bytes([0x60]),
        17: bytes([0x01, 0x11]),
        20: bytes([0x01, 0x14]),
        21: bytes([0x01, 0x15]),
        127: bytes([0x01, 0x7F]),
        128: bytes([0x02, 0x80, 0x00]),
        255: bytes([0x02, 0xFF, 0x00]),
        256: bytes([0x02, 0x00, 0x01]),
        32768: bytes([0x03, 0x00, 0x80, 0x00]),
    }
    for number, encoded in expected_ints.items():
        if script_int(number) != encoded:
            raise SystemExit("script int diverged for %s" % number)
        passed += 1
    one = bytes([0x11]) * 32
    if build(one, 32, 0xAE, 1) != bytes([0x51, 0x20]) + one + bytes([0x51, 0xAE]):
        raise SystemExit("schnorr one-key script diverged")
    passed += 1
    if build(one, 32, 0xAE, 0) != bytes([0x00, 0x20]) + one + bytes([0x51, 0xAE]):
        raise SystemExit("schnorr required-zero script diverged")
    passed += 1
    two = bytes([0x11]) * 32 + bytes([0x22]) * 32
    if build(two, 32, 0xAE, 2) != (
        bytes([0x52, 0x20]) + bytes([0x11]) * 32 + bytes([0x20]) + bytes([0x22]) * 32 + bytes([0x52, 0xAE])
    ):
        raise SystemExit("schnorr two-key script diverged")
    passed += 1
    seventeen = bytes([0x44]) * (32 * 17)
    seventeen_script = build(seventeen, 32, 0xAE, 17)
    if seventeen_script[:2] != bytes([0x01, 0x11]) or seventeen_script[-3:] != bytes([0x01, 0x11, 0xAE]):
        raise SystemExit("schnorr seventeen script diverged")
    if len(seventeen_script) != 566:
        raise SystemExit("schnorr seventeen length diverged")
    passed += 1
    twenty_one = bytes([0x55]) * (32 * 21)
    twenty_one_script = build(twenty_one, 32, 0xAE, 21)
    if twenty_one_script[:2] != bytes([0x01, 0x15]) or twenty_one_script[-3:] != bytes([0x01, 0x15, 0xAE]):
        raise SystemExit("schnorr twenty-one script diverged")
    if len(twenty_one_script) != 698:
        raise SystemExit("schnorr twenty-one length diverged")
    passed += 1
    ecdsa = bytes([0x22]) * 33
    if build(ecdsa, 33, 0xA9, 1) != bytes([0x51, 0x21]) + ecdsa + bytes([0x51, 0xA9]):
        raise SystemExit("ecdsa one-key script diverged")
    passed += 1
    status_pins = (
        (0, 32, 0, 2),
        (0, 32, 1, 1),
        (31, 32, 1, 3),
        (33, 32, 1, 3),
        (32, 32, 2, 1),
        (32, 32, 1, 0),
        (32, 32, 0, 0),
        (64, 32, 2, 0),
        (0, 33, 0, 2),
        (0, 33, 1, 1),
        (32, 33, 1, 3),
        (33, 33, 2, 1),
        (33, 33, 1, 0),
        (30302 * 32, 32, 1, 0),
        (30303 * 32, 32, 1, 4),
        (29411 * 33, 33, 1, 0),
        (29412 * 33, 33, 1, 4),
    )
    for key_bytes, key_len, required, expected in status_pins:
        if status(key_bytes, key_len, required) != expected:
            raise SystemExit("status diverged for %s %s %s" % (key_bytes, key_len, required))
        passed += 1
    if build(b"", 32, 0xAE, 0) != b"" or build(b"\x11" * 31, 32, 0xAE, 1) != b"":
        raise SystemExit("rejected script was not empty")
    passed += 1
    source = (HERE / "redeem.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn schnorr_multisig_redeem_status(key_bytes: u64, required: u64) -> u8",
        "pub fn ecdsa_multisig_redeem_status(key_bytes: u64, required: u64) -> u8",
        "pub fn schnorr_multisig_redeem_script(keys: [u8], required: u64) -> Vec<u8>",
        "pub fn ecdsa_multisig_redeem_script(keys: [u8], required: u64) -> Vec<u8>",
        "return redeem_status(key_bytes, 32u64, required)",
        "return redeem_status(key_bytes, 33u64, required)",
        "return build_redeem(keys, 32u64, 0xaeu8, required)",
        "return build_redeem(keys, 33u64, 0xa9u8, required)",
        "if count < required",
        "if count == 0u64",
        "if key_bytes % key_len != 0u64",
        "if body + ints + 1u64 > 1000000u64",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("redeem.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("redeem.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    for banned in ("dstack", "secp", "sign"):
        if banned in source:
            raise SystemExit("redeem.blood contains %s" % banned)
    for token in (
        "schnorr_multisig_redeem_status(0, 0) == 2",
        "schnorr_multisig_redeem_status(0, 1) == 1",
        "schnorr_multisig_redeem_status(31, 1) == 3",
        "schnorr_multisig_redeem_status(32, 2) == 1",
        "script[0] == 0x51u8",
        "script[35] == 0xaeu8",
        "zeroed[0] == 0x00u8",
        "script[0] == 0x52u8",
        "script[68] == 0xaeu8",
        "script[1] == 0x11u8",
        "script[565] == 0xaeu8",
        "big[1] == 0x15u8",
        "big[697] == 0xaeu8",
        "ecdsa_multisig_redeem_status(32, 1) == 3",
        "script[36] == 0xa9u8",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    if "not a script engine" not in readme or "not a signer" not in readme:
        raise SystemExit("readme missing the scope limit")
    if "current_adoption_allowed" not in readme or "live_sync_enabled" not in readme:
        raise SystemExit("readme missing the closed gates")
    for pin in ("0xae", "0xa9", "0x20", "0x21", "01 11", "01 15", "1000000"):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent multisig redeem script")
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
