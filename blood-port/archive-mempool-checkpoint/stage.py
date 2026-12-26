#!/usr/bin/env python3
"""Stage checkpoint overlay into exact previous archive lifecycle."""
from pathlib import Path
import argparse,hashlib,importlib.util,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/"archive-mempool-lifecycle"
sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def stage(root):
 pins={"stage.py":"6648f63c20c2ab1d8ee798b9225905906e5380b0f40e962b7e48787eff065ae4",
 "STAGED-SHA256.txt":"c526da3bd4e71de8c418af38ab1d291518bd03470268e56c0fa5268042097c15",
 "SOURCE-SHA256.txt":"18a7b726c71caaa064d9e7cdde6e760d7e3c131cbc3ff89fc81274e0d794f72b"}
 for n,h in pins.items():assert sha(OLD/n)==h,n
 for line in (OLD/"SOURCE-SHA256.txt").read_text().splitlines():
  h,n=line.split("  ");assert sha(OLD/n)==h,n
 load("prior_archive_mem_lifecycle",OLD/"stage.py").stage(root)
 for n in ("checkpoint.blood","checkpoint_fixture.blood","checkpoint_tests.blood"):
  shutil.copyfile(H/n,root/"mempool"/n)
 files=sorted(x for x in root.rglob("*.blood")if ".blood" not in x.relative_to(root).parts)
 s="".join(f"{sha(x)}  {x.relative_to(root)}\n"for x in files)
 if (H/"STAGED-SHA256.txt").exists():assert s==(H/"STAGED-SHA256.txt").read_text()
 print("Exact prior local lifecycle plus root-pinned candidate checkpoint staged files",len(files),flush=True)
 return s
def main():
 p=argparse.ArgumentParser();p.add_argument("--stage",type=Path,required=True);p.add_argument("--write-pins",action="store_true");a=p.parse_args();a.stage.mkdir(parents=True,exist_ok=True);s=stage(a.stage)
 if a.write_pins:(H/"STAGED-SHA256.txt").write_text(s)
if __name__=="__main__":main()
