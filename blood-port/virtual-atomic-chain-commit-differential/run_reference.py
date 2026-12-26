#!/usr/bin/env python3
from pathlib import Path
import argparse,subprocess,sys,os
H=Path(__file__).resolve().parent;Q=H.parent/'archive-utxo-relative-anchor'
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);a.add_argument('--rustc',required=True,type=Path);a.add_argument('--anchors',type=Path);x=a.parse_args();o=x.stage.resolve();o.mkdir(parents=True,exist_ok=True)
 # Fresh clone regenerates prior actual root snapshots; can alternatively
 # consume independently verified prior exact fixture outputs by pin.
 anchors=x.anchors.resolve()if x.anchors else o/'anchors'
 if not x.anchors:
  subprocess.run([sys.executable,str(Q/'fixture.py'),'--stage',str(anchors)],check=True)
 subprocess.run([sys.executable,str(H/'window_reference.py'),'--stage',str(o/'windows'),'--rustc',str(x.rustc.resolve())],check=True)
 c=o/'commit';c.mkdir(exist_ok=True)
 subprocess.run([sys.executable,str(H/'fixture.py'),'--stage',str(c),'--anchors',str(anchors)],check=True)
 subprocess.run([sys.executable,str(H/'stage_reference.py'),'--stage',str(c)],check=True)
 subprocess.run([str(x.rustc.resolve()),'--edition=2024','-C','opt-level=1','-C','debuginfo=0',str(c/'reference.rs'),'-o',str(c/'reference')],env=dict(os.environ,RUSTC_BOOTSTRAP='1'),check=True)
 (c/'output.txt').write_bytes(subprocess.check_output([str(c/'reference'),str(c/'commit-input.txt')]))
 subprocess.run([sys.executable,str(H/'compare.py'),'--stage',str(c)],check=True)
