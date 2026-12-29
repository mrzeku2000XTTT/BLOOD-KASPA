"""Run VM regressions, then native original and candidate receiver tests."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

from fixture import generate, render
from stage import HERE, stage


def run(workspace, *args, count=None):
    env = dict(os.environ, BLOOD_OFFLINE="1", BLOOD_TOOLCHAIN_AUTO="0", BLOOD_NO_VERDICT_CACHE="1")
    result = subprocess.run(["blood", *args], cwd=workspace, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, timeout=480)
    print(result.stdout, end="", flush=True)
    result.check_returncode()
    if count is not None:
        summary = f"executed={count} passed={count} failed=0 skipped=0 refused=0"
        if summary not in result.stdout:
            raise RuntimeError(f"Expected {summary}")


def main():
    if not __debug__:
        raise RuntimeError("Run without Python optimization to preserve fixture checks")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, required=True,
                        help="Rusty Kaspa v2.3.0 tree or prepared public corpus root")
    args = parser.parse_args()
    if not re.search(r"\b0\.0\.22\b", subprocess.check_output(["blood", "--version"], text=True)):
        raise RuntimeError("Blood 0.0.22 required")
    fixtures = render(generate(args.reference.resolve(strict=True)))
    with TemporaryDirectory(prefix="ordinary-ibd-") as tmp:
        for mode in ("original", "candidate"):
            print(mode, flush=True)
            ws = Path(tmp) / mode
            stage(ws, baseline=(mode == "original"))
            run(ws, "check")
            run(ws, "lint", "session")
            run(ws, "test", "session", "--engine", "vm", count=21)
            # Large generated fixtures exceed the default VM allocation budget.
            # Use identical input bytes for both native runs.
            flag = "true" if mode == "candidate" else "false"
            (ws / "session/generated.blood").write_text(
                fixtures + f"priv fn extended_receiver()->bool {{ {flag} }}\n")
            shutil.copyfile(HERE / "boundary_tests.blood", ws / "session/boundary_tests.blood")
            run(ws, "check")
            run(ws, "lint", "session")
            run(ws, "test", "session", "--engine", "native", "--release",
                "--timeout", "300", count=27)


if __name__ == "__main__":
    main()
