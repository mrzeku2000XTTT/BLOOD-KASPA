"""Stage exact canonical sources and run release-specific offline tests. No network I/O."""
import argparse, hashlib, json, os, subprocess, tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("--expect-repo",required=True,type=Path);p.add_argument("--blood",default="blood");a=p.parse_args()
here=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory(prefix="tn14-range-evidence-") as stage:
 d=Path(stage);env=dict(os.environ,BLOOD_OFFLINE="1",BLOOD_TOOLCHAIN_AUTO="0",BLOOD_NO_VERDICT_CACHE="1",BLOOD_PKG_CACHE=str(d/"pkg-cache"))
 for row in json.loads((here/"inputs.json").read_text()):
  raw=((a.expect_repo if row["kind"]=="main" else here)/row["src"]).read_bytes()
  if hashlib.sha256(raw).hexdigest()!=row["sha256"]:raise SystemExit("input changed: "+row["src"])
  f=d/row["dest"];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(raw)
 (d/"workspace.blood").write_bytes((here/"workspace.blood.in").read_bytes())
 if "0.0.22" not in subprocess.check_output([a.blood,"--version"],text=True):raise SystemExit("Blood 0.0.22 required")
 for args in [["check","app"],["lint","app"],["test","app","--engine","vm"],["test","app","--engine","native","--release"]]:
  subprocess.run([a.blood,"--db",str(d/"db"),*args],cwd=d,env=env,check=True)
