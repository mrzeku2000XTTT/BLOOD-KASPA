#!/usr/bin/env python3
"""Stage the pinned selected-chain owner, then test this additive snapshot.

Canonical chain-map files are hashed and read. This runner does not write them.
"""
from pathlib import Path
import os, subprocess, sys, hashlib, shutil, tempfile
H = Path(__file__).resolve().parent
PORT = H.parent
CHAIN = PORT / "archive-full-selected-chain-map"
OLD = PORT / "archive-full-type-state"
engine = sys.argv[1] if len(sys.argv) > 1 else "vm"
assert engine in ("vm", "native", "check")
git_bash = os.environ.get("GIT_BASH", r"C:\Program Files\Git\bin")
os.environ["PATH"] = git_bash + os.pathsep + os.environ.get("PATH", "")
bash_exe = str(Path(git_bash) / "bash.exe")
site = os.environ.get("BLOOD_SITECUSTOMIZE", r"C:\Users\mrzek\AppData\Local\Temp\blood-nofollow")
os.environ["PYTHONPATH"] = site + os.pathsep + os.environ.get("PYTHONPATH", "")
tmp = os.environ.get("TMPDIR", "").strip()
if tmp:
    os.environ["TMPDIR"] = tmp
B = os.environ.get("BLOOD", "blood")
os.environ.update(BLOOD_OFFLINE="1", BLOOD_TOOLCHAIN_AUTO="0", BLOOD_NO_VERDICT_CACHE="1")
sha = lambda b: hashlib.sha256(b).hexdigest()
def pin_file(rel, digest):
    raw = (H / rel).read_bytes()
    got = sha(raw)
    assert got == digest, (rel, got, digest)
dep = (H / "DEPENDENCY-SHA256.txt").read_text(encoding="utf-8")
for line in dep.splitlines():
    if not line.strip():
        continue
    digest, rel = line.split(None, 1)
    pin_file(rel, digest)
script = (OLD / "run_tests.sh").read_text(encoding="utf-8")
assert sha(script.encode()) == "0b1ac767fa6ecef5acd00aa9b0c123d2a750928d74c515aa1989dd1d44c06a80"
prefix = script[:script.index("export BLOOD_OFFLINE=")]
prefix = prefix[prefix.index('mkdir -p "$scratch/"'):].replace(
    'echo "Full original archive type-state source-only test workspace: $scratch"', "")
with tempfile.TemporaryDirectory(prefix="blood-custom450-", dir=os.environ.get("TMPDIR") or None) as temp:
    d = Path(temp)
    env = os.environ | {"ENGINE": "privacy", "here": str(OLD), "scratch": str(d)}
    subprocess.run([bash_exe, "-euo", "pipefail", "-c", prefix], env=env, check=True)
    subprocess.run([sys.executable, str(CHAIN / "stage.py"), str(d)], check=True)
    shutil.copyfile(CHAIN / "controls_tests.blood", d / "archive-full-disk" / "chain_controls_tests.blood")
    dest = d / "custom450"
    dest.mkdir()
    for name in ("package.blood", "snapshot.blood", "describe_tests.blood"):
        shutil.copyfile(H / name, dest / name)
    members = ',"custom450"'
    if engine in ("native", "check"):
        joint = d / "joint"
        shutil.copyfile(OLD / "joint-package.blood.entry", joint / "package.blood")
        shutil.copyfile(CHAIN / "native_tests.blood", joint / "native_tests.blood")
        shutil.copyfile(H / "joint" / "bind_tests.blood", joint / "custom450_bind_tests.blood")
        oracle = PORT / "archive-full-selected-chain-regression-oracle" / "expected.blood"
        assert sha(oracle.read_bytes()) == "ba950068a55375d43d6ad6ee358a468f9dd83fbd6cb093dc7d40d482961e1329"
        shutil.copyfile(oracle, joint / "chain_expected.blood")
        shutil.copyfile(CHAIN / "fixture.blood", joint / "fixture.blood")
        pkg = (joint / "package.blood").read_text(encoding="utf-8")
        assert pkg.count("deps:[") == 1
        pkg = pkg.replace("deps:[", 'deps:[Dep{name:"kaspa_custom450_daa_snapshot",caps:[.Fs]},', 1)
        (joint / "package.blood").write_text(pkg, encoding="utf-8", newline="\n")
        members = ',"joint","custom450"'
        if engine == "native":
            subprocess.run([sys.executable, str(CHAIN / "generate_corpus.py"), "--emit", str(d / "original-source.bin")], check=True)
    w = d / "workspace.blood"
    w.write_text(w.read_text(encoding="utf-8").replace("],toolchain:", members + "],toolchain:", 1), encoding="utf-8", newline="\n")
    def run(*args):
        subprocess.run([B, *args], cwd=d, env=os.environ, check=True)
    if engine == "vm":
        run("check", "archive-full-disk")
        run("lint", "archive-full-disk")
        run("test", "archive-full-disk", "--engine", "vm", "--timeout", "1200")
        run("check", "custom450")
        run("lint", "custom450")
        run("test", "custom450", "--engine", "vm", "--timeout", "1200")
    elif engine == "check":
        run("check", "custom450")
        run("lint", "custom450")
        run("check", "joint")
        run("lint", "joint")
        run("lint", "archive-full-disk")
    else:
        run("check", "custom450")
        run("lint", "custom450")
        run("test", "custom450", "--engine", "native", "--timeout", "1200")
        run("check", "joint")
        run("lint", "joint")
        run("lint", "archive-full-disk")
        run("test", "archive-full-disk", "--engine", "native", "--timeout", "1200")
        run("test", "joint", "--engine", "native", "--timeout", "2400")
    print("custom450", engine, "ok", flush=True)
