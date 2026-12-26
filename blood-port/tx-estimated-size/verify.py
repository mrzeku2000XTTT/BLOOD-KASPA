"""Independent integer oracle for the transaction size estimate.

Python integers follow pinned Rusty Kaspa v2.3.0
consensus/core/src/mass/mod.rs at 2607c4629fe3eddad4e957247c6955358fc96e04.
HASH_SIZE is 32. SUBNETWORK_ID_SIZE is 20.
This file does not contact a network and does not admit transactions.
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
HASH_SIZE = 32
SUBNETWORK_ID_SIZE = 20
VCVARS = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
CLANG = r"C:\Program Files\LLVM\bin\clang.exe"
SCRATCH = (
    "bk-tx-estimated-size-vcenv.json",
    "bk-tx-estimated-size-vcenv-dump.py",
    "bk-tx-estimated-size-vcenv.cmd",
)


def outpoint_size():
    return HASH_SIZE + 4


def input_size(signature_script_len, version):
    size = outpoint_size()
    size += 8
    size += signature_script_len
    size += 8
    if version >= 1:
        size += 2
    return size


def output_size(script_len, covenant):
    size = 8 + 2 + 8 + script_len
    if covenant:
        size += 2 + HASH_SIZE
    return size


def tx_size(version, inputs, outputs, payload_len):
    size = 2 + 8
    for sig_len in inputs:
        size += input_size(sig_len, version)
    size += 8
    for script_len, covenant in outputs:
        size += output_size(script_len, covenant)
    size += 8
    size += SUBNETWORK_ID_SIZE
    size += 8
    size += HASH_SIZE
    size += 8
    size += payload_len
    return size


def prove():
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    source = (HERE / "size.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    if HASH_SIZE != 32 or SUBNETWORK_ID_SIZE != 20:
        raise SystemExit("pinned widths drifted")
    if outpoint_size() != 36:
        raise SystemExit("outpoint drifted")
    if input_size(0, 0) != 52 or input_size(0, 1) != 54:
        raise SystemExit("input size drifted")
    if output_size(0, False) != 18 or output_size(0, True) != 52:
        raise SystemExit("output size drifted")
    if tx_size(0, [], [], 0) != 94:
        raise SystemExit("empty size drifted")
    if tx_size(0, [], [(0, False)], 0) != 112:
        raise SystemExit("zero output drifted")
    if tx_size(1, [0], [], 0) != 148:
        raise SystemExit("version-1 input drifted")
    known = (
        ("empty", tx_size(0, [], [], 0), 94),
        ("empty-v1", tx_size(1, [], [], 0), 94),
        ("payload-7", tx_size(0, [], [], 7), 101),
        ("output", tx_size(0, [], [(0, False)], 0), 112),
        ("input-v1", tx_size(1, [0], [], 0), 148),
        ("input-v0", tx_size(0, [0], [], 0), 146),
        ("input-v2", tx_size(2, [0], [], 0), 148),
        ("input-10-v1", tx_size(1, [10], [], 0), 158),
        ("input-10-v0", tx_size(0, [10], [], 0), 156),
        ("covenant", tx_size(0, [], [(0, True)], 0), 146),
        ("script-33", tx_size(0, [], [(33, False)], 0), 145),
        ("script-33-cov", tx_size(0, [], [(33, True)], 0), 179),
        ("pair-plain", tx_size(1, [0], [(0, False)], 0), 166),
        ("pair-cov", tx_size(0, [0], [(0, True)], 0), 198),
        ("pair-mixed", tx_size(1, [4], [(33, True)], 9), 246),
        ("two", tx_size(1, [0, 4], [(2, False), (0, True)], 3), 281),
    )
    for name, got, want in known:
        if got != want:
            raise SystemExit("oracle diverged %s %s" % (name, got))
    for sig in range(5):
        for script in range(4):
            for payload in range(3):
                v0 = input_size(sig, 0)
                v1 = input_size(sig, 1)
                plain = output_size(script, False)
                cov = output_size(script, True)
                if v1 != v0 + 2 or v0 != 52 + sig:
                    raise SystemExit("input grid diverged")
                if plain != 18 + script or cov != plain + 34:
                    raise SystemExit("output grid diverged")
                if tx_size(0, [sig], [(script, False)], payload) != 94 + v0 + plain + payload:
                    raise SystemExit("plain grid diverged")
                if tx_size(1, [sig], [(script, True)], payload) != 94 + v1 + cov + payload:
                    raise SystemExit("covenant grid diverged")
    empty_calls = re.findall(r"check_empty\((\d+), (\d+), (\d+)\)", tests)
    input_calls = re.findall(r"check_input\((\d+), (\d+), (\d+)\)", tests)
    output_calls = re.findall(r"check_output\((\d+), (\d+), (\d+)\)", tests)
    pair_calls = re.findall(r"check_pair\((\d+), (\d+), (\d+), (\d+), (\d+), (\d+)\)", tests)
    two_calls = re.findall(
        r"check_two\((\d+), (\d+), (\d+), (\d+), (\d+), (\d+), (\d+), (\d+), (\d+)\)",
        tests,
    )
    if len(empty_calls) < 3 or len(input_calls) < 5 or len(output_calls) < 4 or len(pair_calls) < 3 or len(two_calls) < 1:
        raise SystemExit("tests are missing vectors")
    for version, payload, want in empty_calls:
        if tx_size(int(version), [], [], int(payload)) != int(want):
            raise SystemExit("empty vector diverged %s" % payload)
    for version, sig_len, want in input_calls:
        if tx_size(int(version), [int(sig_len)], [], 0) != int(want):
            raise SystemExit("input vector diverged %s" % sig_len)
    for script_len, flag, want in output_calls:
        if tx_size(0, [], [(int(script_len), int(flag) == 1)], 0) != int(want):
            raise SystemExit("output vector diverged %s" % script_len)
    for version, sig_len, script_len, flag, payload, want in pair_calls:
        got = tx_size(int(version), [int(sig_len)], [(int(script_len), int(flag) == 1)], int(payload))
        if got != int(want):
            raise SystemExit("pair vector diverged %s" % want)
    for version, sig0, sig1, script0, cov0, script1, cov1, payload, want in two_calls:
        got = tx_size(
            int(version),
            [int(sig0), int(sig1)],
            [(int(script0), int(cov0) == 1), (int(script1), int(cov1) == 1)],
            int(payload),
        )
        if got != int(want):
            raise SystemExit("two vector diverged %s" % want)
    for token in (
        "pub fn transaction_estimated_serialized_size(",
        "pub fn transaction_input_estimated_serialized_size(",
        "pub fn outpoint_estimated_serialized_size() -> u64",
        "pub fn transaction_output_estimated_serialized_size(",
        "pub fn hash_size() -> u64 { 32 }",
        "pub fn subnetwork_id_size() -> u64 { 20 }",
        "if version >= 1 { size += 2 }",
        "size += signature_script_len",
        "size += script_len",
        "size += payload_len",
        "size += subnetwork_id_size()",
        "size += hash_size()",
    ):
        if token not in source:
            raise SystemExit("size.blood missing %s" % token)
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("let mut is rejected by this compiler")
    for banned in (
        "checked_covering_script_units",
        "grams_per_sigop_count_unit",
        "saturating_add",
        "saturating_sub",
        "checked_sub",
        "utxo_plurality",
        "calc_storage_mass",
        "GetHeaders",
        "mempool",
    ):
        if banned in source or banned in tests:
            raise SystemExit("other mass arm leaked into this package")
    for token in (
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
        "hash_size() == 32",
        "subnetwork_id_size() == 20",
        "check_empty(0, 0, 94)",
        "check_output(0, 0, 112)",
        "check_input(1, 0, 148)",
        "assert v1 == v0 + 2",
        "assert cov == plain + 34",
        "length_grid",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    if "not a mempool admission decision" not in readme or "not a serializer" not in readme:
        raise SystemExit("readme missing the scope limit")
    if "HASH_SIZE" not in readme or "SUBNETWORK_ID_SIZE" not in readme:
        raise SystemExit("readme missing the pinned widths")
    if "storage mass" not in readme or "UTXO plurality" not in readme:
        raise SystemExit("readme must name the excluded mass paths")
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent transaction estimated size")
    print("PASS source ledger", len(ledger.read_bytes().splitlines()), "files")


def source_ledger():
    rows = []
    for path in sorted(HERE.rglob("*")):
        if not path.is_file():
            continue
        if path.name == "SOURCE-SHA256.txt":
            continue
        if path.suffix == ".pyc" or "__pycache__" in path.parts or ".blood" in path.parts:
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
