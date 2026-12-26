"""Independent oracle for P2SH spend-script concatenation.

script_hash_spend_script prepends prefix unchanged, then appends the
canonical data push of redeem from pay_to_script_hash_signature_script
in crypto/txscript/src/standard.rs at
2607c4629fe3eddad4e957247c6955358fc96e04. It does not hash the redeem
script and does not create the prefix. The 1000000 script budget applies
only to the canonical redeem encoding. Element length above 1000000 is
none after that check. Python checks the pins, including a 999995-byte
redeem that fits and a 999996-byte redeem that is none. No network.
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
    "bk-hashspend-vcenv.json",
    "bk-hashspend-vcenv-dump.py",
    "bk-hashspend-vcenv.cmd",
)
SCRIPT_BUDGET = 1000000
ELEMENT_CAP = 1000000


def redeem_encoded_len(redeem):
    n = len(redeem)
    if n == 0:
        return 1
    if n == 1 and 1 <= redeem[0] <= 16:
        return 1
    if n == 1 and redeem[0] == 0x81:
        return 1
    if n <= 75:
        return n + 1
    if n <= 255:
        return n + 2
    if n <= 65535:
        return n + 3
    return n + 5


def canonical_redeem(redeem):
    n = len(redeem)
    if n == 0:
        return bytes([0x00])
    if n == 1 and redeem[0] == 0x81:
        return bytes([0x4F])
    if n == 1 and 1 <= redeem[0] <= 16:
        return bytes([0x50 + redeem[0]])
    if n <= 75:
        head = bytes([n])
    elif n <= 255:
        head = bytes([0x4C, n])
    elif n <= 65535:
        head = bytes([0x4D, n & 255, (n >> 8) & 255])
    else:
        head = bytes([
            0x4E,
            n & 255,
            (n >> 8) & 255,
            (n >> 16) & 255,
            (n >> 24) & 255,
        ])
    return head + redeem


def script_hash_spend_script(prefix, redeem):
    n = len(redeem)
    encoded = redeem_encoded_len(redeem)
    if encoded > SCRIPT_BUDGET:
        return None
    if n > ELEMENT_CAP:
        return None
    return prefix + canonical_redeem(redeem)


def prove():
    passed = 0
    pins = (
        (b"", b"", bytes([0x00])),
        (bytes([0x01, 0x02]), b"", bytes([0x01, 0x02, 0x00])),
        (b"", bytes([0x01]), bytes([0x51])),
        (b"", bytes([0x81]), bytes([0x4F])),
        (b"", bytes([0x00]), bytes([0x01, 0x00])),
        (b"", bytes([0x02, 0x03]), bytes([0x02, 0x02, 0x03])),
        (bytes([0xAA]), bytes([0x02, 0x03]), bytes([0xAA, 0x02, 0x02, 0x03])),
        (b"", bytes([0x10]), bytes([0x60])),
        (b"", bytes([0x11]), bytes([0x01, 0x11])),
    )
    for prefix, redeem, expected in pins:
        got = script_hash_spend_script(prefix, redeem)
        if got != expected:
            raise SystemExit("pin diverged for prefix %s redeem %s" % (prefix.hex(), redeem.hex()))
        if hashlib.blake2b(redeem, digest_size=32).digest() == got:
            raise SystemExit("redeem was hashed")
        passed += 1
    seventy_six = script_hash_spend_script(b"", bytes([0x22]) * 76)
    if seventy_six is None or seventy_six[:2] != bytes([0x4C, 0x4C]) or len(seventy_six) != 78:
        raise SystemExit("76-byte pin diverged")
    if seventy_six[2:] != bytes([0x22]) * 76:
        raise SystemExit("76-byte payload diverged")
    passed += 1
    two_fifty_six = script_hash_spend_script(b"", bytes([0x44]) * 256)
    if two_fifty_six is None or two_fifty_six[:3] != bytes([0x4D, 0x00, 0x01]) or len(two_fifty_six) != 259:
        raise SystemExit("256-byte pin diverged")
    if two_fifty_six[3:] != bytes([0x44]) * 256:
        raise SystemExit("256-byte payload diverged")
    passed += 1
    marked = script_hash_spend_script(bytes([0xAA]), bytes([0x22]) * 76)
    if marked is None or marked[0] != 0xAA or marked[1:3] != bytes([0x4C, 0x4C]):
        raise SystemExit("prefix was not left unchanged")
    passed += 1
    fit = bytes([0x22]) * 999995
    got_fit = script_hash_spend_script(b"", fit)
    if got_fit is None or len(got_fit) != 1000000:
        raise SystemExit("999995-byte redeem did not fit")
    if got_fit[:5] != bytes([0x4E, 0x3B, 0x42, 0x0F, 0x00]) or got_fit[5:] != fit:
        raise SystemExit("999995-byte encoding diverged")
    passed += 1
    if script_hash_spend_script(b"", bytes([0x22]) * 999996) is not None:
        raise SystemExit("999996-byte redeem was accepted")
    passed += 1
    if script_hash_spend_script(b"", bytes([0x22]) * 1000000) is not None:
        raise SystemExit("1000000-byte redeem was accepted")
    passed += 1
    if script_hash_spend_script(b"", bytes([0x22]) * 1000001) is not None:
        raise SystemExit("element length above 1000000 was accepted")
    passed += 1
    wide_prefix = bytes([0xAB]) * 1000001
    wide = script_hash_spend_script(wide_prefix, b"")
    if wide != wide_prefix + bytes([0x00]):
        raise SystemExit("prefix length was charged against the redeem budget")
    passed += 1
    wide_fit = script_hash_spend_script(bytes([0x01, 0x02]), fit)
    if wide_fit is None or wide_fit[:2] != bytes([0x01, 0x02]) or len(wide_fit) != 1000002:
        raise SystemExit("prefix plus a fitting redeem was rejected")
    passed += 1
    source = (HERE / "spend.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    if "sign" in source.lower():
        raise SystemExit("library source contains sign")
    passed += 1
    for banned in ("canonical_data_push", "explicit_data_push", "let mut"):
        if banned in source or banned in tests:
            raise SystemExit("package contains %s" % banned)
        passed += 1
    budget_at = source.find("if encoded > 1000000")
    element_at = source.find("if n > 1000000")
    if budget_at < 0 or element_at < 0 or budget_at > element_at:
        raise SystemExit("budget check is not before the element check")
    passed += 1
    if source.count("pub fn") != 3:
        raise SystemExit("unexpected public function count")
    passed += 1
    for token in (
        "pub fn script_hash_spend_script(prefix: [u8], redeem: [u8]) -> Option<Vec<u8>>",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
        "priv fn redeem_encoded_len(redeem: [u8]) -> u64",
        "out.push_bytes(prefix)",
        "out.push(0x00)",
        "out.push(0x4f)",
        "out.push(0x4c)",
        "out.push(0x4d)",
        "out.push(0x4e)",
        "redeem[0] == 0x81",
        "redeem[0] >= 1 && redeem[0] <= 16",
        "+ 0x50",
        "out.push_bytes(redeem)",
        "return .None",
        "return .Some(out)",
        "2607c4629fe3eddad4e957247c6955358fc96e04",
        "does not hash",
        "does not create the prefix",
    ):
        if token not in source:
            raise SystemExit("spend.blood missing %s" % token)
        passed += 1
    if source.count("//") != 1:
        raise SystemExit("spend.blood comment count is not 1")
    passed += 1
    for token in ("999995", "999996"):
        if token in tests:
            raise SystemExit("blood tests allocate %s" % token)
        passed += 1
    for token in (
        "script_hash_spend_script(empty, empty)",
        "empty_both[0] == 0x00",
        "script_hash_spend_script([0x01, 0x02], empty)",
        "prefix_empty[2] == 0x00",
        "script_hash_spend_script(empty, [0x01])",
        "one[0] == 0x51",
        "script_hash_spend_script(empty, [0x81])",
        "neg[0] == 0x4f",
        "script_hash_spend_script(empty, [0x00])",
        "zero[0] == 0x01 && zero[1] == 0x00",
        "script_hash_spend_script(empty, [0x02, 0x03])",
        "two[0] == 0x02 && two[1] == 0x02 && two[2] == 0x03",
        "script_hash_spend_script([0xaa], [0x02, 0x03])",
        "marked[0] == 0xaa",
        "repeat_byte(76, 0x22)",
        "seventy_six[0] == 0x4c && seventy_six[1] == 0x4c",
        "repeat_byte(256, 0x44)",
        "two_fifty_six[0] == 0x4d && two_fifty_six[1] == 0x00 && two_fifty_six[2] == 0x01",
        "sixteen[0] == 0x60",
        "eleven[0] == 0x01 && eleven[1] == 0x11",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
        passed += 1
    lines = readme.splitlines()
    if not any("not a script engine" in line and "not a signer" in line for line in lines):
        raise SystemExit("readme does not keep both limits on one line")
    passed += 1
    for token in (
        "pay_to_script_hash_signature_script",
        "2607c4629fe3eddad4e957247c6955358fc96e04",
        "script_hash_spend_script",
        "does not hash",
        "does not create the prefix",
        "0x51",
        "0x60",
        "0x4f",
        "0x4c",
        "0x4d",
        "0x4e",
        "999995",
        "999996",
        "1000000",
        "current_adoption_allowed",
        "live_sync_enabled",
    ):
        if token not in readme:
            raise SystemExit("readme missing %s" % token)
        passed += 1
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    passed += 1
    print("PASS independent script hash spend")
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
