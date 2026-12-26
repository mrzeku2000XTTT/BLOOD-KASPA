"""Independent oracle for 20-byte subnetwork ids.

Native, coinbase, and registry are exact 20-byte values. Python checks
those byte strings. No network.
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
    "bk-subnet-vcenv.json",
    "bk-subnet-vcenv-dump.py",
    "bk-subnet-vcenv.cmd",
)


def from_byte(first):
    return bytes([first]) + bytes(19)


def is_native(blob):
    return blob == bytes(20)


def is_coinbase(blob):
    return blob == from_byte(1)


def is_registry(blob):
    return blob == from_byte(2)


def is_builtin(blob):
    return is_coinbase(blob) or is_registry(blob)


def prove():
    passed = 0
    native = bytes(20)
    coinbase = from_byte(1)
    registry = from_byte(2)
    other = from_byte(3)
    if native != bytes(20) or coinbase != bytes([1]) + bytes(19) or registry != bytes([2]) + bytes(19):
        raise SystemExit("reserved id bytes diverged")
    passed += 3
    if not is_native(native) or is_builtin(native) or not (is_native(native) or is_builtin(native)):
        raise SystemExit("native classification diverged")
    passed += 1
    if not is_coinbase(coinbase) or not is_builtin(coinbase) or is_native(coinbase):
        raise SystemExit("coinbase classification diverged")
    passed += 1
    if not is_registry(registry) or not is_builtin(registry) or is_coinbase(registry):
        raise SystemExit("registry classification diverged")
    passed += 1
    if is_native(other) or is_coinbase(other) or is_registry(other) or is_builtin(other):
        raise SystemExit("first byte 3 was classified")
    passed += 1
    if is_native(bytes(19)) or is_native(bytes(21)) or is_builtin(bytes(19)):
        raise SystemExit("wrong length was classified")
    passed += 1
    dirty = bytearray(coinbase)
    dirty[19] = 1
    if is_coinbase(bytes(dirty)) or is_builtin(bytes(dirty)):
        raise SystemExit("dirty coinbase tail was accepted")
    passed += 1
    lane = bytes([1, 2, 3, 4]) + bytes(16)
    if len(lane) != 20 or lane[:4] != bytes([1, 2, 3, 4]) or lane[4:] != bytes(16):
        raise SystemExit("namespace bytes diverged")
    if is_native(lane) or is_builtin(lane):
        raise SystemExit("user lane was reserved")
    passed += 1
    if bytes(4) + bytes(16) != native:
        raise SystemExit("zero namespace was not native")
    passed += 1
    source = (HERE / "id.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn subnetwork_is_native(id: [u8]) -> bool",
        "pub fn subnetwork_is_coinbase(id: [u8]) -> bool",
        "pub fn subnetwork_is_registry(id: [u8]) -> bool",
        "pub fn subnetwork_is_builtin(id: [u8]) -> bool",
        "pub fn subnetwork_is_builtin_or_native(id: [u8]) -> bool",
        "pub fn subnetwork_from_byte(first: u8) -> Vec<u8>",
        "pub fn subnetwork_from_namespace(prefix: [u8]) -> Option<Vec<u8>>",
        "id[0] == 1",
        "id[0] == 2",
        "prefix.len() != 4",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("id.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("id.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    for banned in ("dstack", "secp", "sign"):
        if banned in source:
            raise SystemExit("id.blood contains %s" % banned)
    for token in (
        "subnetwork_is_native(native) == true",
        "subnetwork_is_coinbase(coinbase) == true",
        "subnetwork_is_registry(registry) == true",
        "subnetwork_is_builtin(other) == false",
        "subnetwork_is_native(short) == false",
        "subnetwork_is_coinbase(none) == false",
        "subnetwork_is_registry(none) == false",
        "subnetwork_is_coinbase(dirty) == false",
        "subnetwork_from_namespace(empty) == .None",
        "subnetwork_is_native(zero_ns) == true",
        "lane[3] == 4",
        "subnetwork_is_builtin(lane) == false",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    if "not a script engine" not in readme or "not a signer" not in readme:
        raise SystemExit("readme missing the scope limit")
    if "current_adoption_allowed" not in readme or "live_sync_enabled" not in readme:
        raise SystemExit("readme missing the closed gates")
    for pin in ("20", "0x01", "0x02", "0x03", "19"):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent subnetwork id")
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
