#!/usr/bin/env python3
from pathlib import Path
import argparse,subprocess,sys,os,hashlib
H=Path(__file__).resolve().parent
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);a.add_argument('--rustc',required=True,type=Path);x=a.parse_args();o=x.stage.resolve();o.mkdir(parents=True,exist_ok=True)
 subprocess.run([sys.executable,str(H/'window_reference.py'),'--stage',str(o/'windows'),'--rustc',str(x.rustc.resolve())],check=True)
 c=o/'calc';c.mkdir(exist_ok=True)
 for f in ['fixture.py','stage_reference.py']:subprocess.run([sys.executable,str(H/f),'--stage',str(c)],check=True)
 subprocess.run([str(x.rustc.resolve()),'--edition=2024','-C','opt-level=1','-C','debuginfo=0',str(c/'reference.rs'),'-o',str(c/'reference')],env=dict(os.environ,RUSTC_BOOTSTRAP='1'),check=True)
 (c/'output.txt').write_bytes(subprocess.check_output([str(c/'reference'),str(c/'input.txt'),str(c/'virtual.txt')]))
 subprocess.run([sys.executable,str(H/'compare.py'),'--stage',str(c)],check=True)
