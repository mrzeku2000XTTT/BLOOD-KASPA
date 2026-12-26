#!/usr/bin/env python3
"""Reuse exact archive candidate checkpoint and existing reward package."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/"archive-mempool-checkpoint"
sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def stage(root):
 assert not any(root.iterdir())
 pins={"stage.py":"69d6c09f87c5a83923a12b8b1de30070d8c50ee193023cd407fdce411b5714dc","STAGED-SHA256.txt":"49931deee1970dae304d61b9a5069853872fc3e167f0f4fb905cd0c22a446700","SOURCE-SHA256.txt":"7b6cf120f6785eb565744d8907160444c07007ce35f3cad361dddd2208bfca8f"}
 for n,h in pins.items():assert sha(OLD/n)==h,n
 for line in (OLD/"SOURCE-SHA256.txt").read_text().splitlines():
  h,n=line.split("  ");assert sha(OLD/n)==h,n
 load("prior_archive_mempool_checkpoint",OLD/"stage.py").stage(root)
 c=root/"coinbase";c.mkdir()
 for n in ("package","coinbase","params","subsidies","genesis"):shutil.copyfile(P/"coinbase-reward"/(n+".blood"),c/(n+".blood"))
 for n in ("selection","selection_tests"):shutil.copyfile(H/(n+".blood"),root/"mempool"/(n+".blood"))
 shutil.copyfile(H/"test_sources.blood",root/"disk/template_test_sources.blood")
 f=root/"mempool/package.blood";s=f.read_text();a='deps:[';assert s.count(a)==1
 # The existing core merkle/header/body packages already staged; grant only
 # their ordinary dependency names to the existing mempool test module.
 f.write_text(s.replace(a,'deps:[Dep{name:"kaspa_coinbase_reward"},Dep{name:"kaspa_header_parser"},Dep{name:"kaspa_merkle"},Dep{name:"kaspa_block_body_validation"},',1))
 f=root/"workspace.blood";f.write_text('Workspace {members:'+json.dumps(sorted(x.name for x in root.iterdir()if x.is_dir()))+',toolchain:"0.0.22"}\n')
 files=sorted(x for x in root.rglob("*.blood")if ".blood"not in x.relative_to(root).parts)
 s="".join(f"{sha(x)}  {x.relative_to(root)}\n"for x in files)
 if (H/"STAGED-SHA256.txt").exists():assert s==(H/"STAGED-SHA256.txt").read_text()
 print("Exact prior archived pool/checkpoint and shared reward selection staged files",len(files),flush=True);return s
def main():
 p=argparse.ArgumentParser();p.add_argument("--stage",type=Path,required=True);p.add_argument("--write-pins",action="store_true");a=p.parse_args();a.stage.mkdir(parents=True,exist_ok=True);s=stage(a.stage)
 if a.write_pins:(H/"STAGED-SHA256.txt").write_text(s)
if __name__=="__main__":main()
