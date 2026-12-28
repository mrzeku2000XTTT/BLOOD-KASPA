"""Independent oracle for cumulative SeqCommitActiveCollapsedNode absorption.

One-chunk keyed BLAKE3, domain SeqCommitActiveCollapsedNode right-padded
with zero bytes to 32. Each digest is the hash of every chunk so far.
Hashing only the last chunk must not match. std.crypto has no keyed
BLAKE3. This is not a sequence-commit engine. These digests were not a
separate published test_blake3_vectors row.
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
DOMAIN = b"SeqCommitActiveCollapsedNode"
CHUNKS = [
    b"",
    bytes([1]),
    bytes.fromhex("05c77e2c4720528b7ad92b30347028d1b4538be748308830a8e285073c04a0cd"),
    bytes([0x2A]) * 64,
    bytes(8),
]
EXPECTED = [
    "4e7eddeb55cb8ed57c5e6b8864cd26e8c8482814ae5c3a48f5dcfe385c18224c",
    "4719565d410eaad96895344500d06e4ca8c9f5dd7e78805e22598e37fcd5bb14",
    "f4e8dbf45ba3429f402308150db17b1f802acdbea643870b6415cc59588a2ea9",
    "496d56cfec8428d221f343b812c38cbf2c093bdab9ef352024127068ef0b5f57",
    "3cd331cb3053f7c67901f935ba9e302eb4f1753982e45a73a60791c93e6e9de5",
]
IV = [0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A, 0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19]
PERM = [2, 6, 3, 10, 7, 0, 4, 13, 1, 11, 12, 5, 9, 14, 15, 8]
MASK = (1 << 32) - 1
VCVARS = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
CLANG = r"C:\Program Files\LLVM\bin\clang.exe"
SCRATCH = (
    "bk-scacn-vcenv.json",
    "bk-scacn-vcenv-dump.py",
    "bk-scacn-vcenv.cmd",
)


def rotate(n, b):
    return ((n >> b) | (n << (32 - b))) & MASK


def compress(cv, block, block_len, flags):
    state = cv[:] + IV[:4] + [0, 0, block_len, flags]
    words = list(struct.unpack("<16I", block.ljust(64, b"\0")))

    def mix(a, b, c, d, x, y):
        state[a] = (state[a] + state[b] + x) & MASK
        state[d] = rotate(state[d] ^ state[a], 16)
        state[c] = (state[c] + state[d]) & MASK
        state[b] = rotate(state[b] ^ state[c], 12)
        state[a] = (state[a] + state[b] + y) & MASK
        state[d] = rotate(state[d] ^ state[a], 8)
        state[c] = (state[c] + state[d]) & MASK
        state[b] = rotate(state[b] ^ state[c], 7)

    for round_index in range(7):
        mix(0, 4, 8, 12, words[0], words[1])
        mix(1, 5, 9, 13, words[2], words[3])
        mix(2, 6, 10, 14, words[4], words[5])
        mix(3, 7, 11, 15, words[6], words[7])
        mix(0, 5, 10, 15, words[8], words[9])
        mix(1, 6, 11, 12, words[10], words[11])
        mix(2, 7, 8, 13, words[12], words[13])
        mix(3, 4, 9, 14, words[14], words[15])
        if round_index != 6:
            words = [words[i] for i in PERM]
    return [state[i] ^ state[i + 8] for i in range(8)]


def digest(message):
    if len(message) > 1024 or len(DOMAIN) > 32:
        raise SystemExit("one-chunk keyed BLAKE3 only")
    cv = list(struct.unpack("<8I", DOMAIN.ljust(32, b"\0")))
    blocks = [message[i:i + 64] for i in range(0, len(message), 64)] or [b""]
    for index, block in enumerate(blocks):
        flags = 16 + (1 if index == 0 else 0) + (2 + 8 if index + 1 == len(blocks) else 0)
        cv = compress(cv, block, len(block), flags)
    return struct.pack("<8I", *cv).hex()


def prove():
    source = (HERE / "hash.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    if len(DOMAIN) != 28 or DOMAIN.decode("ascii") != "SeqCommitActiveCollapsedNode":
        raise SystemExit("domain bytes diverged")
    if DOMAIN[-1] != 101:
        raise SystemExit("domain last byte diverged")
    if DOMAIN.ljust(32, b"\0")[28:] != bytes(4):
        raise SystemExit("key padding diverged")
    absorbed = b""
    for index, chunk in enumerate(CHUNKS):
        absorbed = absorbed + chunk
        got = digest(absorbed)
        if got != EXPECTED[index]:
            raise SystemExit("cumulative digest diverged")
    if digest(CHUNKS[-1]) == EXPECTED[-1]:
        raise SystemExit("last chunk alone matched the cumulative digest")
    if digest(CHUNKS[2]) == EXPECTED[2]:
        raise SystemExit("32-byte chunk alone matched the cumulative digest")
    if digest(CHUNKS[3]) == EXPECTED[3]:
        raise SystemExit("0x2a chunk alone matched the cumulative digest")
    if digest(CHUNKS[1]) != EXPECTED[1]:
        raise SystemExit("empty prefix should leave the 0x01 digest unchanged")
    lengths = [0, 1, 33, 97, 105]
    total = 0
    for index, chunk in enumerate(CHUNKS):
        total += len(chunk)
        if total != lengths[index]:
            raise SystemExit("absorbed length diverged")
    for token in (
        "std.hash.blake3_keyed(active_collapsed_node_key(), data)",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
        "state.absorbed.push_bytes(chunk)",
        'b"SeqCommitActiveCollapsedNode"',
    ):
        if token not in source:
            raise SystemExit("hash.blood missing %s" % token)
    for token in EXPECTED:
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    for token in (
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
        "last_chunk_alone_differs",
        "pinned_cumulative",
        "domain.len() == 28",
        "domain[27] == 101u8",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    if "not a sequence-commit engine" not in readme:
        raise SystemExit("readme missing the scope limit")
    if "one-chunk oracle that reproduced the official ActiveLeaf vectors" not in readme:
        raise SystemExit("readme missing the oracle provenance")
    if "not a separate published test_blake3_vectors row" not in readme:
        raise SystemExit("readme missing the unpublished-row note")
    if "current_adoption_allowed" not in readme or "live_sync_enabled" not in readme:
        raise SystemExit("readme missing the closed gates")
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent active collapsed node hash")
    print("PASS vectors", len(EXPECTED))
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
