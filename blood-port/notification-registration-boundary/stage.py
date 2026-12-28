import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DRAFT = "b461b19b9febc04128c9b36da6df72129b669954"
PINS = json.loads((HERE / "PINS.json").read_text(encoding="utf-8"))


def main():
    repo = Path(sys.argv[1])
    dest = Path(sys.argv[2])
    dest.mkdir(parents=True)
    for rel, digest in PINS["unchanged_rpc_parity"].items():
        data = subprocess.check_output(["git", "show", DRAFT + ":" + rel], cwd=repo)
        got = hashlib.sha256(data).hexdigest()
        if got != digest:
            raise SystemExit(rel + " " + got)
        target = dest / "rpc-parity" / Path(rel).name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    extra = (HERE / "notify_boundary_tests.blood").read_bytes()
    (dest / "rpc-parity" / "notify_boundary_tests.blood").write_bytes(extra)
    lines = []
    for path in sorted((dest / "rpc-parity").iterdir()):
        lines.append(hashlib.sha256(path.read_bytes()).hexdigest() + "  " + path.name)
    (dest / "STAGED-SHA256.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
