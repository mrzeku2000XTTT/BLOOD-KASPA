#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,json,runpy,sys,os,subprocess,gzip
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
from stage_reference import stage
Q=P/'trusted-cover-rust-reference-differential'
prior=runpy.run_path(str(Q/'run_reference.py'),run_name='prior_full_archive')
def fixture(o):
 pin=prior['fixture'](o/'input.txt');hs,lv,_=prior['load']()
 c=(P/'archive-ibd-witness-loopback/ACTUAL-ARCHIVE-IBD.json').read_bytes();assert sha(c)=='3e5280881371b4432bbdd643cdaaf43d94f470595d72fb7dc644120ae1749502';order=json.loads(c)['header_body_order'];assert len(order)==115
 i={h['hash']:j for j,h in enumerate(hs)};high=720;path=high
 while path>602:path=i[hs[path]['parentsByLevel'][0][0]]
 assert path==602 and hs[high]['blueScore']-hs[602]['blueScore']<128
 (o/'fixture.rs').write_text('const VERSIONS:&[u16]=&'+str([h['version']for h in hs])+';\nconst P206_ORDER:&[usize]=&'+str(order)+';\nconst P602_HIGH:usize='+str(high)+';\n')
 return pin
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--stage',required=True,type=Path);p.add_argument('--rustc',required=True,type=Path);p.add_argument('--reuse',action='store_true');x=p.parse_args();o=x.stage.resolve();o.mkdir(parents=True,exist_ok=True)
 if not x.reuse:
  print('input',fixture(o),flush=True);stage(R,o)
  subprocess.run([str(x.rustc.resolve()),'--edition=2024','-C','opt-level=1','-C','debuginfo=0',str(o/'reference.rs'),'-o',str(o/'reference')],check=True,env=dict(os.environ,RUSTC_BOOTSTRAP='1'))
 subprocess.run([str(o/'reference'),str(o/'input.txt'),str(o)],check=True)
