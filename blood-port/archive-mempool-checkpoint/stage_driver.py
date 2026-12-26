#!/usr/bin/env python3
"""Include only the separate fixture lab executable in a fresh exact stage."""
from pathlib import Path
import argparse,hashlib,shutil
from stage import stage
H=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument("--stage",type=Path,required=True);p.add_argument("--write-pins",action="store_true");a=p.parse_args();a.stage.mkdir(parents=True,exist_ok=True);stage(a.stage)
 x=a.stage/"mempool";shutil.copyfile(H/"checkpoint_driver.blood.entry",x/"main.blood")
 # Test-only helper definitions are excluded from normal native build;
 # copy these exact reviewed original pure assertions into this lab stage,
 # not into active node packages or prior source.
 old=x/"lifecycle_tests.blood";latest=x/"checkpoint_tests.blood"
 a0=old.read_text().split('test "native durable archive mempool lifecycle',1)[0]
 a1=latest.read_text().split("priv fn put_test_checkpoint",1)[0]
 assert a0.startswith("namespace kaspa.mempool_validation") and a1.startswith("namespace kaspa.mempool_validation")
 (x/"checkpoint_lab_helpers.blood").write_text(a0+"\n"+a1.split("\n",1)[1])
 old.unlink();latest.unlink()
 f=x/"package.blood";s=f.read_text();a0='src:".",caps:[.Fs]';assert s.count(a0)==1;f.write_text(s.replace(a0,'src:".",entry:"kaspa.mempool_validation.main",caps:[.Fs,.Env,.Stdio]',1))
 files=sorted(x for x in a.stage.rglob("*.blood")if ".blood" not in x.relative_to(a.stage).parts)
 manifest="".join(f"{hashlib.sha256(x.read_bytes()).hexdigest()}  {x.relative_to(a.stage)}\n"for x in files)
 out=H/"DRIVER-STAGED-SHA256.txt"
 if a.write_pins:out.write_text(manifest)
 else:assert out.read_text()==manifest
 print("Offline checkpoint lab entry staged separately; actual node unchanged.",len(files))
if __name__=="__main__":main()
