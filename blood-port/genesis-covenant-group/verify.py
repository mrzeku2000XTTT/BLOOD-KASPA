"""Independent oracle for GenesisCovenantGroup borsh bytes.

Python checks the pins with int.to_bytes(2, "little") and
int.to_bytes(4, "little"). No network.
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
    "bk-gencov-vcenv.json",
    "bk-gencov-vcenv-dump.py",
    "bk-gencov-vcenv.cmd",
)
U32_MAX = 4294967295


def encode(authorizing_input, outputs):
    if authorizing_input < 0 or authorizing_input > 65535:
        return None
    if len(outputs) > U32_MAX:
        return None
    for value in outputs:
        if value < 0 or value > U32_MAX:
            return None
    out = int(authorizing_input).to_bytes(2, "little")
    out += len(outputs).to_bytes(4, "little")
    for value in outputs:
        out += int(value).to_bytes(4, "little")
    return out


def group_ok(encoded):
    if len(encoded) < 6:
        return False
    count = int.from_bytes(encoded[2:6], "little")
    return len(encoded) == 6 + count * 4


def authorizing_of(encoded):
    if not group_ok(encoded):
        return None
    return int.from_bytes(encoded[0:2], "little")


def outputs_of(encoded):
    if not group_ok(encoded):
        return None
    count = int.from_bytes(encoded[2:6], "little")
    values = []
    for index in range(count):
        at = 6 + index * 4
        values.append(int.from_bytes(encoded[at:at + 4], "little"))
    return values


def prove():
    passed = 0
    zero = encode(0, [])
    if zero != bytes(6) or zero != int(0).to_bytes(2, "little") + int(0).to_bytes(4, "little"):
        raise SystemExit("empty group diverged")
    passed += 1
    if authorizing_of(zero) != 0 or outputs_of(zero) != []:
        raise SystemExit("empty group readers diverged")
    passed += 1
    one_zero = encode(0, [0])
    if one_zero != int(0).to_bytes(2, "little") + int(1).to_bytes(4, "little") + int(0).to_bytes(4, "little"):
        raise SystemExit("one zero output diverged")
    passed += 1
    if len(one_zero) != 10 or outputs_of(one_zero) != [0]:
        raise SystemExit("one zero output reader diverged")
    passed += 1
    one = encode(1, [0x11])
    if one[:2] != int(1).to_bytes(2, "little") or one[:2] != b"\x01\x00":
        raise SystemExit("authorizing input 1 prefix diverged")
    passed += 1
    if one[2:6] != int(1).to_bytes(4, "little") or one[6:10] != int(0x11).to_bytes(4, "little"):
        raise SystemExit("output 0x11 diverged")
    passed += 1
    if authorizing_of(one) != 1 or outputs_of(one) != [0x11]:
        raise SystemExit("output 0x11 readers diverged")
    passed += 1
    wide = encode(256, [256])
    if wide[:2] != int(256).to_bytes(2, "little") or wide[:2] != b"\x00\x01":
        raise SystemExit("authorizing input 256 prefix diverged")
    passed += 1
    if wide[6:10] != int(256).to_bytes(4, "little") or wide[6:10] != b"\x00\x01\x00\x00":
        raise SystemExit("output 256 diverged")
    passed += 1
    if authorizing_of(wide) != 256 or outputs_of(wide) != [256]:
        raise SystemExit("output 256 readers diverged")
    passed += 1
    top = encode(65535, [U32_MAX])
    if top[:2] != int(65535).to_bytes(2, "little") or top[:2] != b"\xff\xff":
        raise SystemExit("authorizing input 65535 prefix diverged")
    passed += 1
    if top[6:10] != int(U32_MAX).to_bytes(4, "little") or top[6:10] != b"\xff\xff\xff\xff":
        raise SystemExit("output u32 max diverged")
    passed += 1
    if authorizing_of(top) != 65535 or outputs_of(top) != [U32_MAX]:
        raise SystemExit("output u32 max readers diverged")
    passed += 1
    pair = encode(7, [1, 256])
    if pair[2:6] != int(2).to_bytes(4, "little") or outputs_of(pair) != [1, 256]:
        raise SystemExit("two outputs diverged")
    passed += 1
    if encode(0, [U32_MAX + 1]) is not None or encode(1, [1, U32_MAX + 1]) is not None:
        raise SystemExit("output above u32 max was accepted")
    passed += 1
    if encode(2, [U32_MAX + 1, 1]) is not None:
        raise SystemExit("leading output above u32 max was accepted")
    passed += 1
    if authorizing_of(b"") is not None or outputs_of(b"") is not None:
        raise SystemExit("empty encoding was accepted")
    passed += 1
    if authorizing_of(bytes(5)) is not None or outputs_of(bytes(5)) is not None:
        raise SystemExit("encoded length 5 was accepted")
    passed += 1
    if authorizing_of(bytes(7)) is not None or outputs_of(bytes([0xFF]) * 9) is not None:
        raise SystemExit("encoded length 7 or 9 was accepted")
    passed += 1
    short_count = b"\x00\x00" + int(1).to_bytes(4, "little")
    if authorizing_of(short_count) is not None or outputs_of(short_count) is not None:
        raise SystemExit("count without payload was accepted")
    passed += 1
    extra = bytes(6) + b"\x01\x00\x00\x00"
    if authorizing_of(extra) is not None or outputs_of(extra) is not None:
        raise SystemExit("trailing bytes were accepted")
    passed += 1
    for authorizing_input in (0, 1, 7, 255, 256, 257, 49374, 65535):
        for outputs in ([], [0], [0x11], [256], [1, 256], [0, U32_MAX], [U32_MAX]):
            encoded = encode(authorizing_input, outputs)
            if encoded is None or len(encoded) != 6 + 4 * len(outputs):
                raise SystemExit("round trip length diverged")
            if encoded[:2] != int(authorizing_input).to_bytes(2, "little"):
                raise SystemExit("round trip prefix diverged")
            if encoded[2:6] != int(len(outputs)).to_bytes(4, "little"):
                raise SystemExit("round trip count diverged")
            if authorizing_of(encoded) != authorizing_input or outputs_of(encoded) != list(outputs):
                raise SystemExit("round trip readers diverged")
            passed += 1
    source = (HERE / "genesis_covenant_group.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn genesis_covenant_group_bytes(authorizing_input: u16, outputs: [u64]) -> Option<Vec<u8>>",
        "pub fn genesis_covenant_group_authorizing_input(encoded: [u8]) -> Option<u16>",
        "pub fn genesis_covenant_group_outputs(encoded: [u8]) -> Option<Vec<u64>>",
        "outputs[i] > 4294967295u64",
        "encoded.len() < 6",
        "encoded.len() != 6 + tail",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("genesis_covenant_group.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("genesis_covenant_group.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    if "sign" in source:
        raise SystemExit("genesis_covenant_group.blood contains sign")
    for banned in ("blake2b", "blake3", "std.hash", "std.crypto"):
        if banned in source:
            raise SystemExit("genesis_covenant_group.blood contains %s" % banned)
    for token in (
        "genesis_covenant_group_bytes(0u16, empty)",
        "encoded.len() == 6",
        "encoded[i] == 0u8",
        "input == 0u16",
        "outputs.len() == 0",
        "zero_out.len() == 10",
        "zero_out[2] == 1u8",
        "zero_outputs[0] == 0u64",
        "genesis_covenant_group_bytes(1u16, seventeen)",
        "one[0] == 1u8",
        "one[1] == 0u8",
        "one[6] == 17u8",
        "one_input == 1u16",
        "one_outputs[0] == 17u64",
        "genesis_covenant_group_bytes(256u16, wide_outputs)",
        "wide[0] == 0u8",
        "wide[1] == 1u8",
        "wide[7] == 1u8",
        "wide_input == 256u16",
        "wide_back[0] == 256u64",
        "genesis_covenant_group_bytes(65535u16, top_outputs)",
        "top[0] == 255u8",
        "top[1] == 255u8",
        "top[9] == 255u8",
        "top_input == 65535u16",
        "top_back[0] == 4294967295u64",
        "two_back[0] == 1u64",
        "two_back[1] == 256u64",
        "genesis_covenant_group_bytes(0u16, too_big) == .None",
        "genesis_covenant_group_bytes(1u16, second_big) == .None",
        "genesis_covenant_group_bytes(2u16, first_big) == .None",
        "genesis_covenant_group_authorizing_input(enc5) == .None",
        "genesis_covenant_group_outputs(enc5) == .None",
        "genesis_covenant_group_authorizing_input(enc7) == .None",
        "genesis_covenant_group_outputs(enc9) == .None",
        "genesis_covenant_group_authorizing_input(short_count) == .None",
        "genesis_covenant_group_outputs(extra) == .None",
        "genesis_covenant_group_outputs(short_pair) == .None",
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
    for pin in ("01 00", "00 01", "ff ff", "256", "65535", "4294967295", "4294967296", "0x11"):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent genesis covenant group")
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
