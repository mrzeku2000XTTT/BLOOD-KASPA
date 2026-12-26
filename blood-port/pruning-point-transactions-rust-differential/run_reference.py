#!/usr/bin/env python3
from pathlib import Path
import argparse,os,subprocess,sys,hashlib
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest()
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);a.add_argument('--rustc',required=True,type=Path);x=a.parse_args();o=x.stage.resolve();o.mkdir(parents=True,exist_ok=True)
 for f in ['fixture.py','stage_reference.py']:subprocess.run([sys.executable,str(H/f),'--stage',str(o)],check=True)
 subprocess.run([str(x.rustc.resolve()),'--edition=2024','-C','opt-level=1','-C','debuginfo=0',str(o/'reference.rs'),'-o',str(o/'reference')],env=dict(os.environ,RUSTC_BOOTSTRAP='1'),check=True)
 (o/'output.txt').write_bytes(subprocess.check_output([str(o/'reference'),str(o/'input.txt')]))
 subprocess.run([sys.executable,str(H/'compare.py'),'--stage',str(o)],check=True)
