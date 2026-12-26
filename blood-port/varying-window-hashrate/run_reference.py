#!/usr/bin/env python3
from pathlib import Path
import os,argparse,subprocess,tempfile,sys
from stage_reference import stage
from fixture import generate
from compare import compare
def run(root):
 root.mkdir(parents=True,exist_ok=True);stage(root,False);generate(root,False)
 subprocess.run([os.environ.get('RUSTC','rustc'),'--edition=2024','-C','opt-level=1','-C','debuginfo=0',str(root/'reference.rs'),'-o',str(root/'reference')],env=os.environ|{'RUSTC_BOOTSTRAP':'1'},check=True)
 subprocess.run([str(root/'reference'),str(root/'input.txt'),str(root/'output.bin')],check=True)
 compare(root/'fixture.bin',root/'output.bin',False)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--keep',type=Path);x=a.parse_args()
 if x.keep:run(x.keep.resolve())
 else:
  with tempfile.TemporaryDirectory(prefix='varying-rust-',dir=os.environ.get('TMPDIR'))as t:run(Path(t))
