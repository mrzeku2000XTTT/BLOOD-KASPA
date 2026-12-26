"""Independent compact-target difficulty ratio reference.

The arithmetic follows pinned Rusty Kaspa v2.3.0 Uint256::as_f64 and
get_difficulty_ratio. Python integers are exact. The final conversion uses
IEEE-754 binary64, the same width as Rust f64. This file does not contact a
network and does not claim a current virtual difficulty.
"""
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PORT = HERE.parent
MASK64 = (1 << 64) - 1
MASK256 = (1 << 256) - 1
MAX_TARGET = (1 << 255) - 1
VCVARS = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
CLANG = r"C:\Program Files\LLVM\bin\clang.exe"


def lz64(word):
    if word == 0:
        return 64
    return 64 - word.bit_length()


def bit_length(limbs):
    for index in range(3, -1, -1):
        if limbs[index]:
            return 64 * (index + 1) - lz64(limbs[index])
    return 0


def wrapping_shl(limbs, shift):
    amount = shift % 256 if shift >= 256 else shift
    words = amount // 64
    bits = amount % 64
    out = [0, 0, 0, 0]
    for index in range(words, 4):
        out[index] = (limbs[index - words] << bits) & MASK64
    if bits:
        leftover = 64 - bits
        for index in range(words + 1, 4):
            out[index] |= limbs[index - 1 - words] >> leftover
    return out


def as_f64_bits(limbs):
    zero = all(word == 0 for word in limbs)
    leading = 256 - bit_length(limbs)
    aligned = wrapping_shl(limbs, leading)
    mantissa = aligned[3] >> 11
    highest_dropped = (aligned[3] << 53) & MASK64
    highest_bit = (highest_dropped >> 63) != 0
    rest = (highest_dropped << 1) & MASK64
    rest |= aligned[0] | aligned[1] | aligned[2]
    if highest_bit and (rest != 0 or (mantissa & 1) == 1):
        mantissa += 1
    exponent = 0 if zero else 256 + 1021 - leading
    return ((exponent << 52) + mantissa) & MASK64


def limbs_from_int(value):
    value &= MASK256
    return [(value >> (64 * index)) & MASK64 for index in range(4)]


def limbs_from_be(blob):
    limbs = [0, 0, 0, 0]
    for index in range(4):
        limbs[3 - index] = int.from_bytes(blob[index * 8:(index + 1) * 8], "big")
    return limbs


def decode_be(bits):
    exponent = bits >> 24
    if exponent > 34:
        return None
    mantissa = bits & 0xFFFFFF
    byte_offset = 0
    if exponent <= 3:
        mantissa >>= 8 * (3 - exponent)
    else:
        byte_offset = exponent - 3
    if mantissa > 0x7FFFFF:
        mantissa = 0
    out = bytearray(32)
    for index in range(32):
        pos = 31 - index
        if byte_offset <= pos < byte_offset + 3:
            out[index] = (mantissa >> (8 * (pos - byte_offset))) & 255
    return bytes(out)


def rust_compact_int(bits):
    unshifted = bits >> 24
    if unshifted <= 3:
        mantissa = (bits & 0xFFFFFF) >> (8 * (3 - unshifted))
        shift = 0
    else:
        mantissa = bits & 0xFFFFFF
        shift = 8 * ((bits >> 24) - 3)
    if mantissa > 0x7FFFFF:
        return 0
    return (mantissa << shift) & MASK256


def f64_bits(number):
    return int.from_bytes(struct.pack(">d", number), "big")


def ratio_bits(bits):
    blob = decode_be(bits)
    if blob is None:
        return None
    magnitude = int.from_bytes(blob, "big")
    if magnitude != rust_compact_int(bits):
        raise SystemExit("compact decode diverged for %s" % bits)
    if magnitude == 0:
        return None
    numerator = struct.unpack(">d", as_f64_bits(limbs_from_int(MAX_TARGET)).to_bytes(8, "big"))[0]
    denominator = struct.unpack(">d", as_f64_bits(limbs_from_be(blob)).to_bytes(8, "big"))[0]
    return f64_bits(numerator / denominator)


MAX_BITS = as_f64_bits(limbs_from_int(MAX_TARGET))
RATIOS = {
    486722099: None,
    511705087: None,
    545259519: None,
    505527324: None,
    503787339: None,
    503787567: None,
    503788694: None,
    16842752: None,
    25165824: None,
}
for word in list(RATIOS):
    RATIOS[word] = ratio_bits(word)
REJECTS = [0, 16777215, 75497472, 587202561]
MAGNITUDES = {
    1: as_f64_bits(limbs_from_int(1)),
    128: as_f64_bits(limbs_from_int(128)),
    1 << 53: as_f64_bits(limbs_from_int(1 << 53)),
    (1 << 53) + 1: as_f64_bits(limbs_from_int((1 << 53) + 1)),
    (1 << 53) + 2: as_f64_bits(limbs_from_int((1 << 53) + 2)),
    (1 << 53) + 3: as_f64_bits(limbs_from_int((1 << 53) + 3)),
    MAX_TARGET: MAX_BITS,
}


def source_ledger():
    rows = []
    for path in sorted(HERE.rglob("*")):
        if not path.is_file() or path.name == "SOURCE-SHA256.txt" or "__pycache__" in path.parts:
            continue
        rel = path.relative_to(HERE).as_posix()
        rows.append("%s  %s" % (hashlib.sha256(path.read_bytes()).hexdigest(), rel))
    return ("\n".join(rows) + "\n").encode("ascii")


def prove():
    if f64_bits(float("5.78960446186581e76")) != MAX_BITS:
        raise SystemExit("decimal literal is not as_f64(2^255-1)")
    if MAGNITUDES[1] != 4607182418800017408:
        raise SystemExit("as_f64(1) drifted")
    if MAGNITUDES[1 << 53] != MAGNITUDES[(1 << 53) + 1]:
        raise SystemExit("tie-to-even did not hold 2^53")
    if MAGNITUDES[(1 << 53) + 3] == MAGNITUDES[1 << 53]:
        raise SystemExit("2^53+3 did not round upward")
    if RATIOS[545259519] == 4607182418800017408:
        raise SystemExit("compact minimum collapsed to exactly 1")
    for bits in REJECTS:
        if ratio_bits(bits) is not None:
            raise SystemExit("expected None for %s" % bits)
    text = (HERE / "tests.blood").read_text(encoding="utf-8")
    source = (HERE / "ratio.blood").read_text(encoding="utf-8")
    if str(MAX_BITS) not in source or str(MAX_BITS) not in text:
        raise SystemExit("max target bits missing")
    for pattern in list(MAGNITUDES.values()) + list(RATIOS.values()):
        if str(pattern) not in text:
            raise SystemExit("tests.blood missing bit pattern %s" % pattern)
    for bits in list(RATIOS) + REJECTS:
        if str(bits) not in text:
            raise SystemExit("tests.blood missing compact word %s" % bits)
    if "current_adoption_allowed() == false" not in text or "live_sync_enabled() == false" not in text:
        raise SystemExit("adoption gates are not asserted closed")
    if "den == 0.0" not in source:
        raise SystemExit("zero-target guard missing")
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent as_f64 and difficulty ratio")
    print("max_bits", MAX_BITS)
    print("compact_minimum", RATIOS[545259519])
    print("mainnet", RATIOS[486722099])
    print("PASS source ledger", len(ledger.read_bytes().splitlines()), "files")


def blood_executable():
    chosen = os.environ.get("BLOOD_EXE", "").strip()
    if chosen:
        return chosen
    found = shutil.which("blood")
    if found:
        return found
    raise SystemExit("blood executable not found; set BLOOD_EXE")


def stage_workspace():
    dest = Path(tempfile.mkdtemp(prefix="bk-ratio-"))
    package = dest / "ratio"
    package.mkdir()
    for source in sorted(HERE.glob("*.blood")):
        shutil.copyfile(source, package / source.name)
    compact = dest / "compact"
    compact.mkdir()
    codec = PORT / "difficulty"
    for name in ("package.blood", "target.blood"):
        shutil.copyfile(codec / name, compact / name)
    (dest / "workspace.blood").write_bytes(
        ('Workspace { members: %s, toolchain: "0.0.22" }\n' % json.dumps(["ratio", "compact"])).encode("ascii")
    )
    return dest


def base_env():
    env = dict(os.environ)
    env["BLOOD_TOOLCHAIN_AUTO"] = "0"
    env["BLOOD_OFFLINE"] = "1"
    env["BLOOD_NO_VERDICT_CACHE"] = "1"
    return env


def native_env():
    out = Path(tempfile.gettempdir()) / "bk-ratio-vcenv.json"
    helper = Path(tempfile.gettempdir()) / "bk-ratio-vcenv-dump.py"
    helper.write_bytes(
        ("import json, os, pathlib\npathlib.Path(%r).write_bytes(json.dumps(dict(os.environ)).encode())\n" % str(out)).encode("ascii")
    )
    script = Path(tempfile.gettempdir()) / "bk-ratio-vcenv.cmd"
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
    env = json.loads(out.read_bytes())
    env["BLOOD_TOOLCHAIN_AUTO"] = "0"
    env["BLOOD_OFFLINE"] = "1"
    env["BLOOD_NO_VERDICT_CACHE"] = "1"
    env["BLOOD_CC"] = CLANG
    return env


def run_blood(dest, args, env):
    print("RUN", " ".join(args), flush=True)
    result = subprocess.run([blood_executable()] + args, cwd=dest, env=env, check=False)
    if result.returncode != 0:
        raise SystemExit("blood failed %s" % result.returncode)


def run_engine(engine):
    prove()
    dest = stage_workspace()
    env = native_env() if engine == "native" else base_env()
    try:
        run_blood(dest, ["check", "ratio"], env)
        lint = subprocess.run(
            [blood_executable(), "lint", "ratio"],
            cwd=dest,
            env=env,
            check=False,
            capture_output=True,
        )
        lint_text = lint.stdout.decode("utf-8", "replace") + lint.stderr.decode("utf-8", "replace")
        print(lint_text.strip())
        if lint.returncode != 0 or "0 lint findings" not in lint_text:
            raise SystemExit("lint findings")
        timeout = "600" if engine == "native" else "180"
        args = ["test", "ratio", "--engine", engine, "--timeout", timeout]
        if engine == "native":
            args.append("--release")
        run_blood(dest, args, env)
        print("PASS blood", engine)
    finally:
        shutil.rmtree(dest, ignore_errors=True)


def main():
    if "--ledger" in sys.argv:
        (HERE / "SOURCE-SHA256.txt").write_bytes(source_ledger())
        print("wrote ledger", len(source_ledger().splitlines()))
    if "--engine" in sys.argv:
        index = sys.argv.index("--engine")
        run_engine(sys.argv[index + 1])
        return
    if "--ledger" not in sys.argv:
        prove()


if __name__ == "__main__":
    main()
