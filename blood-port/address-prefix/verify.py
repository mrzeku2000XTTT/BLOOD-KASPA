"""Independent oracle for the four address Prefix strings.

Python checks kaspa, kaspatest, kaspasim, and kaspadev, then the rejected
names. No network and no bech32 payload decode.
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
    "bk-addrprefix-vcenv.json",
    "bk-addrprefix-vcenv-dump.py",
    "bk-addrprefix-vcenv.cmd",
)
NAMES = {
    0: bytes([107, 97, 115, 112, 97]),
    1: bytes([107, 97, 115, 112, 97, 116, 101, 115, 116]),
    2: bytes([107, 97, 115, 112, 97, 115, 105, 109]),
    3: bytes([107, 97, 115, 112, 97, 100, 101, 118]),
}
REJECTED = (
    b"Kaspa",
    b"KASPA",
    b"kaspa-mainnet",
    b"a",
    b"b",
    b"",
    b"kasp",
    b"kaspaa",
    b"kaspaTest",
    b"KASPADEV",
)


def from_name(text):
    for kind, name in NAMES.items():
        if text == name:
            return kind
    return None


def name_of(kind):
    return NAMES.get(kind)


def prove():
    passed = 0
    if NAMES[0] != b"kaspa" or NAMES[1] != b"kaspatest":
        raise SystemExit("kaspa or kaspatest bytes diverged")
    passed += 1
    if NAMES[2] != b"kaspasim" or NAMES[3] != b"kaspadev":
        raise SystemExit("kaspasim or kaspadev bytes diverged")
    passed += 1
    for kind, name in NAMES.items():
        if from_name(name) != kind or name_of(kind) != name:
            raise SystemExit("prefix round trip diverged for %s" % kind)
        if from_name(name.upper()) is not None:
            raise SystemExit("upper case was accepted for %s" % name)
        passed += 1
    for bad in REJECTED:
        if from_name(bad) is not None:
            raise SystemExit("rejected name was accepted: %r" % bad)
        passed += 1
    for kind in (4, 5, 255):
        if name_of(kind) is not None:
            raise SystemExit("kind %s was accepted" % kind)
        passed += 1
    if from_name(b"kaspa") != 0 or from_name(b"kaspatest") == 0:
        raise SystemExit("kaspa kind diverged")
    passed += 1
    source = (HERE / "address_prefix.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn address_prefix_from_name(text: [u8]) -> Option<u8>",
        "pub fn address_prefix_name(kind: u8) -> Option<Vec<u8>>",
        "[107, 97, 115, 112, 97]",
        "[107, 97, 115, 112, 97, 116, 101, 115, 116]",
        "[107, 97, 115, 112, 97, 115, 105, 109]",
        "[107, 97, 115, 112, 97, 100, 101, 118]",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("address_prefix.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("address_prefix.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    if "sign" in source:
        raise SystemExit("address_prefix.blood contains sign")
    for banned in ("blake2b", "blake3", "std.hash", "std.crypto", "bech32"):
        if banned in source:
            raise SystemExit("address_prefix.blood contains %s" % banned)
    for token in (
        "address_prefix_from_name(kaspa) == .Some(0)",
        "name0.len() == 5",
        "name0[0] == 107u8",
        "name0[4] == 97u8",
        "address_prefix_from_name(name0) == .Some(0)",
        "address_prefix_from_name(kaspatest) == .Some(1)",
        "name1.len() == 9",
        "name1[5] == 116u8",
        "name1[8] == 116u8",
        "address_prefix_from_name(name1) == .Some(1)",
        "address_prefix_from_name(kaspasim) == .Some(2)",
        "name2.len() == 8",
        "name2[5] == 115u8",
        "name2[7] == 109u8",
        "address_prefix_from_name(name2) == .Some(2)",
        "address_prefix_from_name(kaspadev) == .Some(3)",
        "name3[5] == 100u8",
        "name3[7] == 118u8",
        "address_prefix_from_name(name3) == .Some(3)",
        "address_prefix_from_name(titled) == .None",
        "address_prefix_from_name(upper) == .None",
        "address_prefix_from_name(dashed) == .None",
        "address_prefix_from_name(a) == .None",
        "address_prefix_from_name(b) == .None",
        "address_prefix_from_name(empty) == .None",
        "address_prefix_from_name(short) == .None",
        "address_prefix_from_name(longer) == .None",
        "address_prefix_name(4) == .None",
        "address_prefix_name(5) == .None",
        "address_prefix_name(255) == .None",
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
    for pin in ("kaspa", "kaspatest", "kaspasim", "kaspadev", "Kaspa", "KASPA", "kaspa-mainnet", "Kind 4"):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent address prefix")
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
