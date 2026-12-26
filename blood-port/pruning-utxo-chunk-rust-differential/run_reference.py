#!/usr/bin/env python3
from pathlib import Path
import argparse,os,subprocess,sys,hashlib
H=Path(__file__).resolve().parent;Q=H.parent/'pruning-snapshot-rust-reference-differential';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);a.add_argument('--rustc',required=True,type=Path);a.add_argument('--reuse',action='store_true');x=a.parse_args();o=x.stage.resolve();o.mkdir(parents=True,exist_ok=True)
 if not x.reuse:
  subprocess.run([sys.executable,str(Q/'fixture.py'),'--stage',str(o)],check=True)
  subprocess.run([sys.executable,str(H/'stage_reference.py'),'--stage',str(o)],check=True)
  assert (H/'RUST-SOURCE-PINS.json').read_bytes()==(o/'UTXO-RUST-SOURCE-PINS.json').read_bytes()
  subprocess.run([str(x.rustc.resolve()),'--edition=2024','-C','opt-level=1','-C','debuginfo=0',str(o/'reference.rs'),'-o',str(o/'reference')],env=dict(os.environ,RUSTC_BOOTSTRAP='1'),check=True)
 subprocess.run([str(o/'reference'),str(o/'input.txt'),str(o/'output.bin')],check=True)
 subprocess.run([sys.executable,str(H/'compare.py'),'--stage',str(o)],check=True)
 print('original normalized output',sha(o/'output.bin'))
