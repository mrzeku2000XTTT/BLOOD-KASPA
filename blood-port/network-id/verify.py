"""Independent oracle for NetworkId names and default ports.

The rules follow consensus/core/src/network.rs at
2607c4629fe3eddad4e957247c6955358fc96e04. No network.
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
    "bk-netid-vcenv.json",
    "bk-netid-vcenv-dump.py",
    "bk-netid-vcenv.cmd",
)
KINDS = {"mainnet": 0, "testnet": 1, "devnet": 2, "simnet": 3}
RPC = {0: 16110, 1: 16210, 2: 16610, 3: 16510}
BORSH = {0: 17110, 1: 17210, 2: 17610, 3: 17510}
JSON_PORT = {0: 18110, 1: 18210, 2: 18610, 3: 18510}


def pack(kind, flag, suffix):
    return bytes([kind, flag]) + struct.pack("<I", suffix)


def parse_name(text):
    if isinstance(text, bytes):
        text = text.decode("ascii")
    if text == "":
        return None
    parts = text.split("-")
    if len(parts) > 2:
        return None
    kind = KINDS.get(parts[0].lower())
    if kind is None:
        return None
    if len(parts) == 1:
        if kind == 1:
            return None
        return pack(kind, 0, 0)
    token = parts[1]
    if token == "" or not token.isdigit():
        return None
    if int(token) > 0xFFFFFFFF:
        return None
    return pack(kind, 1, int(token))


def p2p(blob):
    if blob is None or len(blob) != 6 or blob[0] > 3 or blob[1] not in (0, 1):
        return None
    suffix = struct.unpack_from("<I", blob, 2)[0]
    if blob[1] == 0 and suffix != 0:
        return None
    kind = blob[0]
    if kind == 0:
        return 16111
    if kind == 1:
        if blob[1] == 1 and suffix == 10:
            return 16211
        if blob[1] == 1 and suffix == 12:
            return 16311
        return 16411
    if kind == 2:
        return 16611
    return 16511


def prove():
    passed = 0
    mainnet = parse_name("mainnet")
    if mainnet != pack(0, 0, 0) or p2p(mainnet) != 16111 or RPC[0] != 16110:
        raise SystemExit("mainnet diverged")
    passed += 1
    if parse_name("Mainnet") != mainnet or parse_name("TESTNET") is not None:
        raise SystemExit("case rules diverged")
    passed += 1
    if parse_name("TESTNET-10") != parse_name("testnet-10"):
        raise SystemExit("testnet case diverged")
    passed += 1
    ten = parse_name("testnet-10")
    twelve = parse_name("testnet-12")
    other = parse_name("testnet-88")
    if p2p(ten) != 16211 or p2p(twelve) != 16311 or p2p(other) != 16411:
        raise SystemExit("testnet ports diverged")
    passed += 1
    if ten[2] != 10 or struct.unpack_from("<I", twelve, 2)[0] != 12:
        raise SystemExit("suffix bytes diverged")
    passed += 1
    if parse_name("testnet") is not None or parse_name("testnet-x") is not None:
        raise SystemExit("bad testnet was accepted")
    passed += 1
    if parse_name("testnet-10-x") is not None or parse_name("") is not None or parse_name("gamenet") is not None:
        raise SystemExit("rejected name was accepted")
    passed += 1
    if p2p(parse_name("devnet")) != 16611 or p2p(parse_name("simnet")) != 16511:
        raise SystemExit("devnet or simnet port diverged")
    passed += 1
    if RPC[2] != 16610 or RPC[3] != 16510 or BORSH[2] != 17610 or JSON_PORT[3] != 18510:
        raise SystemExit("type ports diverged")
    passed += 1
    suffixed = parse_name("mainnet-7")
    if suffixed != pack(0, 1, 7) or p2p(suffixed) != 16111:
        raise SystemExit("suffixed mainnet diverged")
    passed += 1
    if parse_name("testnet-4294967295") != pack(1, 1, 4294967295):
        raise SystemExit("max suffix diverged")
    passed += 1
    if parse_name("testnet-4294967296") is not None:
        raise SystemExit("overflow suffix was accepted")
    passed += 1
    prefixed = "kaspa-" + "testnet-10"
    if not prefixed.startswith("kaspa-") or parse_name(prefixed[6:]) != ten:
        raise SystemExit("prefixed testnet diverged")
    passed += 1
    if parse_name("kaspa-testnet"[6:]) is not None:
        raise SystemExit("prefixed bare testnet was accepted")
    passed += 1
    if "KASPA-mainnet".startswith("kaspa-"):
        raise SystemExit("prefix case was ignored")
    passed += 1
    source = (HERE / "id.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn network_type_from_name(name: [u8]) -> Option<u8>",
        "pub fn network_id_from_name(name: [u8]) -> Option<Vec<u8>>",
        "pub fn network_id_name(encoded: [u8]) -> Option<Vec<u8>>",
        "pub fn network_id_p2p_port(encoded: [u8]) -> Option<u16>",
        "pub fn network_id_from_prefixed(text: [u8]) -> Option<Vec<u8>>",
        "pub fn network_type_rpc_port(kind: u8) -> Option<u16>",
        "pub fn network_type_borsh_port(kind: u8) -> Option<u16>",
        "pub fn network_type_json_port(kind: u8) -> Option<u16>",
        "if kind == 1 {",
        "return .Some(16111)",
        "return .Some(16211)",
        "return .Some(16311)",
        "return .Some(16411)",
        "return .Some(16611)",
        "return .Some(16511)",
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
        "p2p == 16111",
        "rpc == 16110",
        "port10 == 16211",
        "port12 == 16311",
        "port88 == 16411",
        "dev_port == 16611",
        "sim_port == 16511",
        "network_id_from_name(bare) == .None",
        "network_id_from_name(extra) == .None",
        "network_id_from_prefixed(upper_prefix) == .None",
        "port == 16111",
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    if "not a script engine" not in readme or "not a signer" not in readme:
        raise SystemExit("readme missing the scope limit")
    for pin in ("16111", "16211", "16311", "16611", "16511", "testnet"):
        if pin not in readme:
            raise SystemExit("readme missing %s" % pin)
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent network id")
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
