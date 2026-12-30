"""Independent oracle for fork activation scores.

Python checks the pinned ForkActivation comparisons. No network and no block admission.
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
    "bk-fork-vcenv.json",
    "bk-fork-vcenv-dump.py",
    "bk-fork-vcenv.cmd",
)

U64_MAX = 18446744073709551615


def fork_is_active(activation, current):
    return current >= activation


def fork_delayed_by(activation, delta):
    if activation == 0 or activation == U64_MAX:
        return activation
    if delta > U64_MAX - activation:
        return U64_MAX
    return activation + delta


def fork_early_by(activation, delta):
    if activation == 0 or activation == U64_MAX:
        return activation
    if activation < delta:
        return 0
    return activation - delta


def fork_within_from_activation(activation, current, span):
    if activation == 0:
        return False
    if current < activation:
        return False
    if span > U64_MAX - activation:
        return True
    return current < activation + span


def fork_distance_before_activation(activation, current, span):
    if current >= activation:
        return None
    if span > U64_MAX - current or current + span > activation:
        return activation - current
    return None


def prove():
    passed = 0
    active_pins = (
        (0, 0, True),
        (0, 1, True),
        (0, U64_MAX, True),
        (100, 99, False),
        (100, 100, True),
        (100, 101, True),
        (U64_MAX, U64_MAX - 1, False),
        (U64_MAX, U64_MAX, True),
    )
    for activation, current, expected in active_pins:
        got = fork_is_active(activation, current)
        if got != expected:
            raise SystemExit("active %s %s diverged: %s" % (activation, current, got))
        passed += 1
    delayed_pins = (
        (0, 0, 0),
        (0, 50, 0),
        (0, U64_MAX, 0),
        (U64_MAX, 0, U64_MAX),
        (U64_MAX, 5, U64_MAX),
        (100, 50, 150),
        (100, 0, 100),
        (U64_MAX - 1, 5, U64_MAX),
        (U64_MAX - 1, 1, U64_MAX),
        (U64_MAX - 1, 0, U64_MAX - 1),
        (2, U64_MAX, U64_MAX),
        (U64_MAX - 2, 2, U64_MAX),
    )
    for activation, delta, expected in delayed_pins:
        got = fork_delayed_by(activation, delta)
        if got != expected:
            raise SystemExit("delayed %s %s diverged: %s" % (activation, delta, got))
        passed += 1
    early_pins = (
        (0, 0, 0),
        (0, 40, 0),
        (0, U64_MAX, 0),
        (U64_MAX, 0, U64_MAX),
        (U64_MAX, 40, U64_MAX),
        (100, 40, 60),
        (3, 5, 0),
        (100, 100, 0),
        (100, 0, 100),
        (5, 3, 2),
        (2, U64_MAX, 0),
        (U64_MAX - 1, 1, U64_MAX - 2),
    )
    for activation, delta, expected in early_pins:
        got = fork_early_by(activation, delta)
        if got != expected:
            raise SystemExit("early %s %s diverged: %s" % (activation, delta, got))
        passed += 1
    within_pins = (
        (0, 0, 10, False),
        (0, 100, 10, False),
        (100, 100, 10, True),
        (100, 109, 10, True),
        (100, 110, 10, False),
        (100, 100, 0, False),
        (100, 99, 10, False),
        (U64_MAX, U64_MAX, 1, True),
        (U64_MAX, U64_MAX, 0, False),
        (U64_MAX, U64_MAX - 1, 5, False),
        (U64_MAX - 1, U64_MAX - 1, 2, True),
        (1, 1, U64_MAX, True),
    )
    for activation, current, span, expected in within_pins:
        got = fork_within_from_activation(activation, current, span)
        if got != expected:
            raise SystemExit("within %s %s %s diverged: %s" % (activation, current, span, got))
        passed += 1
    distance_pins = (
        (100, 90, 10, None),
        (100, 90, 11, 10),
        (100, 99, 2, 1),
        (50, 50, 100, None),
        (10, 0, U64_MAX, 10),
        (100, 101, 1, None),
        (100, 0, 100, None),
        (100, 0, 101, 100),
        (U64_MAX, U64_MAX - 1, 1, None),
        (U64_MAX, U64_MAX - 1, 2, 1),
    )
    for activation, current, span, expected in distance_pins:
        got = fork_distance_before_activation(activation, current, span)
        if got != expected:
            raise SystemExit("distance %s %s %s diverged: %s" % (activation, current, span, got))
        passed += 1
    if fork_is_active(0, 0) is not True:
        raise SystemExit("score 0 was inactive")
    passed += 1
    if fork_is_active(U64_MAX, U64_MAX - 1) is not False:
        raise SystemExit("never score activated early")
    passed += 1
    source = (HERE / "fork_activation.blood").read_text(encoding="utf-8")
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for token in (
        "pub fn fork_is_active(activation: u64, current: u64) -> bool",
        "return current >= activation",
        "pub fn fork_delayed_by(activation: u64, delta: u64) -> u64",
        "if activation == 0",
        "if activation == SCORE_NEVER",
        "if delta > SCORE_NEVER - activation",
        "return activation + delta",
        "pub fn fork_early_by(activation: u64, delta: u64) -> u64",
        "if activation < delta",
        "return activation - delta",
        "pub fn fork_within_from_activation(activation: u64, current: u64, range: u64) -> bool",
        "if current < activation",
        "if range > SCORE_NEVER - activation",
        "return current < activation + range",
        "pub fn fork_distance_before_activation(activation: u64, current: u64, range: u64) -> Option<u64>",
        "if current >= activation",
        "if range > SCORE_NEVER - current",
        "return .Some(activation - current)",
        "if current + range > activation",
        "priv const SCORE_NEVER: u64 = 18446744073709551615u64",
        "pub fn current_adoption_allowed() -> bool { false }",
        "pub fn live_sync_enabled() -> bool { false }",
    ):
        if token not in source:
            raise SystemExit("fork_activation.blood missing %s" % token)
    if source.count("//") != 1:
        raise SystemExit("fork_activation.blood comment count is not 1")
    if "let mut" in source or "let mut" in tests:
        raise SystemExit("package uses let mut")
    if "sign" in source:
        raise SystemExit("fork_activation.blood contains sign")
    for banned in (
        "blake2b",
        "blake3",
        "std.hash",
        "std.crypto",
        "anticone",
        "muhash",
    ):
        if banned in source:
            raise SystemExit("fork_activation.blood contains %s" % banned)
    for token in (
        "fork_is_active(0, 0) == true",
        "fork_is_active(100, 99) == false",
        "fork_is_active(100, 100) == true",
        "fork_is_active(18446744073709551615u64, 18446744073709551614u64) == false",
        "fork_delayed_by(0, 0) == 0",
        "fork_delayed_by(100, 50) == 150",
        "fork_delayed_by(18446744073709551614u64, 5) == 18446744073709551615u64",
        "fork_early_by(100, 40) == 60",
        "fork_early_by(3, 5) == 0",
        "fork_within_from_activation(0, 0, 10) == false",
        "fork_within_from_activation(100, 100, 10) == true",
        "fork_within_from_activation(100, 109, 10) == true",
        "fork_within_from_activation(100, 110, 10) == false",
        "fork_within_from_activation(100, 100, 0) == false",
        "fork_within_from_activation(100, 99, 10) == false",
        "fork_within_from_activation(18446744073709551615u64, 18446744073709551615u64, 1) == true",
        "fork_distance_before_activation(100, 90, 10) is .None",
        "fork_distance_before_activation(100, 90, 11)",
        "ahead == 10",
        "fork_distance_before_activation(100, 99, 2)",
        "near == 1",
        "fork_distance_before_activation(50, 50, 100) is .None",
        "fork_distance_before_activation(10, 0, 18446744073709551615u64)",
        "from_zero == 10",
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
    for pin in (
        "0 and 0 is true",
        "100 and 99 is false",
        "100 and 100 is true",
        "18446744073709551615 and 18446744073709551614 is false",
        "100 and 50 is 150",
        "18446744073709551614 and 5 is 18446744073709551615",
        "100 and 40 is 60",
        "3 and 5 is 0",
        "Activation 100, current 100, range 10 is true",
        "Activation 100, current 109, range 10 is true",
        "Activation 100, current 110, range 10 is false",
        "Activation 100, current 100, range 0 is false",
        "Activation 100, current 99, range 10 is false",
        "Activation 18446744073709551615, current 18446744073709551615, range 1 is true",
        "Activation 100, current 90, range 10 is none",
        "Activation 100, current 90, range 11 is 10",
        "Activation 100, current 99, range 2 is 1",
        "Activation 50, current 50, range 100 is none",
        "Activation 10, current 0, range 18446744073709551615 is 10",
    ):
        if pin not in readme:
            raise SystemExit("readme missing pin %s" % pin)
    if "does not activate a live network" not in readme:
        raise SystemExit("readme missing the network limit")
    if "does not admit a block" not in readme:
        raise SystemExit("readme missing the block limit")
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent fork activation")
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
