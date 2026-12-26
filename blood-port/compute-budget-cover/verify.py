"""Independent oracle for compute-budget covering script units.

Python integers follow the pinned Rusty Kaspa v2.3.0 formula:
charged = saturating_sub(required, 9999)
budget = ceil(charged / 10000) if that fits in u16, else none.
With these constants that equals floor(required / 10000) inside u16.
This file does not contact a network and does not execute scripts.
"""
import hashlib
import os
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
UNIT = 10000
FREE = UNIT - 1
MAX_BUDGET = 65535
U64_MAX = (1 << 64) - 1
VCVARS = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"
CLANG = r"C:\Program Files\LLVM\bin\clang.exe"


def cover_charged(required):
    charged = required - FREE if required >= FREE else 0
    scaled = charged // UNIT
    if charged % UNIT:
        scaled += 1
    if scaled > MAX_BUDGET:
        return None
    return scaled


def cover_floor(required):
    scaled = required // UNIT
    if scaled > MAX_BUDGET:
        return None
    return scaled


def allowed(budget):
    if budget > MAX_BUDGET:
        return None
    return budget * UNIT + FREE


def prove():
    tests = (HERE / "tests.blood").read_text(encoding="utf-8")
    source = (HERE / "units.blood").read_text(encoding="utf-8")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    covers = re.findall(r"expect_cover\((\d+), (\d+)\)", tests)
    nones = re.findall(r"expect_none\((\d+)\)", tests)
    allows = re.findall(r"expect_allowed\((\d+), (\d+)\)", tests)
    if len(covers) < 15 or len(nones) < 3 or len(allows) < 4:
        raise SystemExit("tests are missing vectors")
    if cover_charged(9999) != 0 or (9999 + FREE) // UNIT == 0:
        raise SystemExit("free allowance collapsed into a budget unit")
    for required_text, budget_text in covers:
        required = int(required_text)
        budget = int(budget_text)
        got = cover_charged(required)
        if got != budget or got != cover_floor(required):
            raise SystemExit("covering vector diverged %s" % required_text)
    for required_text in nones:
        required = int(required_text)
        if cover_charged(required) is not None or cover_floor(required) is not None:
            raise SystemExit("overflow vector accepted %s" % required_text)
        if required <= allowed(MAX_BUDGET):
            raise SystemExit("overflow vector is still coverable")
    for budget_text, units_text in allows:
        budget = int(budget_text)
        units = int(units_text)
        if allowed(budget) != units or cover_charged(units) != budget:
            raise SystemExit("allowed vector diverged %s" % budget_text)
    for budget in range(MAX_BUDGET + 1):
        units = allowed(budget)
        if cover_charged(units) != budget or cover_floor(units) != budget:
            raise SystemExit("budget round trip diverged")
        if budget == MAX_BUDGET:
            if cover_charged(units + 1) is not None:
                raise SystemExit("max budget plus one accepted")
        else:
            if cover_charged(units + 1) != budget + 1:
                raise SystemExit("next budget diverged")
        if budget > 0 and cover_charged(units - 1) != budget:
            raise SystemExit("interior of budget diverged")
    if allowed(MAX_BUDGET + 1) is not None:
        raise SystemExit("budget above u16 accepted")
    rng = random.Random(100009999)
    samples = [
        0,
        1,
        FREE - 1,
        FREE,
        UNIT,
        UNIT + 1,
        2 * UNIT - 1,
        2 * UNIT,
        allowed(MAX_BUDGET) - 1,
        allowed(MAX_BUDGET),
        allowed(MAX_BUDGET) + 1,
        U64_MAX,
    ]
    for _ in range(2000):
        samples.append(rng.randrange(U64_MAX + 1))
    for required in samples:
        charged = cover_charged(required)
        floored = cover_floor(required)
        if charged != floored:
            raise SystemExit("charged and floor forms diverged")
        if charged is None:
            if required // UNIT <= MAX_BUDGET:
                raise SystemExit("none inside u16")
        else:
            if not (charged * UNIT <= required <= allowed(charged)):
                raise SystemExit("budget does not cover the sample")
            if charged > 0 and required <= allowed(charged - 1):
                raise SystemExit("smaller budget already covers")
    for token in (
        "if required >= free",
        "charged = required - free",
        "charged / unit",
        "charged % unit != 0",
        "scaled = scaled + 1",
        "if scaled > max_compute_budget() { return .None }",
        "budget * script_units_per_compute_budget_unit() + free_script_units_per_input()",
    ):
        if token not in source:
            raise SystemExit("units.blood missing %s" % token)
    for token in (
        "current_adoption_allowed() == false",
        "live_sync_enabled() == false",
        "pinned_overflow",
        "allowed_matches_cover",
    ):
        if token not in tests:
            raise SystemExit("tests.blood missing %s" % token)
    if "not script execution" not in readme or "not an adoption permit" not in readme:
        raise SystemExit("readme missing the scope limit")
    ledger = HERE / "SOURCE-SHA256.txt"
    if not ledger.exists() or ledger.read_bytes() != source_ledger():
        raise SystemExit("SOURCE-SHA256.txt does not match the package bytes")
    print("PASS independent compute-budget cover")
    print("PASS source ledger", len(ledger.read_bytes().splitlines()), "files")


def source_ledger(root=HERE):
    rows = []
    for path in root.rglob("*"):
        relative = path.relative_to(root)
        if ".blood" in relative.parts:
            continue
        if not path.is_file() or relative.as_posix() == "SOURCE-SHA256.txt" or "__pycache__" in relative.parts:
            continue
        rows.append((relative.as_posix(), hashlib.sha256(path.read_bytes()).hexdigest()))
    # Sort strings, since WindowsPath compares case-insensitively.
    return "".join("%s  %s\n" % (digest, name) for name, digest in sorted(rows)).encode("ascii")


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


def native_env():
    env = base_env()
    if os.name != "nt":
        return env
    if not env.get("VSCMD_VER") and Path(VCVARS).is_file():
        # Capture in memory. The environment may contain private values.
        result = subprocess.run(
            'cmd.exe /d /u /c call "%s" >nul && set' % VCVARS,
            env=env, stdout=subprocess.PIPE, check=True,
        )
        for line in result.stdout.decode("utf-16-le").splitlines():
            name, sep, value = line.partition("=")
            if name and sep:
                env[name.upper()] = value
    if not env.get("BLOOD_CC") and Path(CLANG).is_file():
        env["BLOOD_CC"] = CLANG
        env["PATH"] = str(Path(CLANG).parent) + os.pathsep + env.get("PATH", "")
    return env


def run_blood(args, env):
    print("RUN", " ".join(args), flush=True)
    result = subprocess.run([blood_executable()] + args, cwd=HERE, env=env, check=False)
    if result.returncode != 0:
        raise SystemExit("blood failed %s" % result.returncode)


def run_engine(engine):
    prove()
    env = native_env() if engine == "native" else base_env()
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


def main():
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
