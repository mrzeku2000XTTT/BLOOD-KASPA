#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,runpy,sys,shutil
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-dynamic-admission';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def exact(p,d):assert sha(p)==d,(p,sha(p));return p
def overlay(root,record=False):
 m=exact(OLD/'PACKAGE-SHA256.txt','f17d2910ee3098e402ccbd5a4cb6a6551633804aac5d1a92a043e32c6d43cff1')
 for l in m.read_text().splitlines():d,f=l.split('  ');exact(OLD/f,d)
 runpy.run_path(str(H/'overlay.py'),run_name='dynamic_joint_scope6_overlay')['apply'](root)
 txt=''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file());out=H/'STAGED-SHA256.txt'
 if record:out.write_text(txt)
 else:assert out.read_text()==txt,'staged mismatch'
 print('Exact dynamic original joint scope6 native sources',len(txt.splitlines()))
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--net',type=Path);a.add_argument('--smt',type=Path);a.add_argument('--base',type=Path);a.add_argument('--record',action='store_true');o=a.parse_args()
 if o.base:
  exact(OLD/'STAGED-SHA256.txt','63bf83737d6aa62dd8b6034c5f5261943d0969cf1f5a2198e0ffd9b938f73149');txt=''.join(f'{sha(p)}  {p.relative_to(o.base)}\n'for p in sorted(o.base.rglob('*'))if p.is_file());assert txt==(OLD/'STAGED-SHA256.txt').read_text();shutil.copytree(o.base,o.stage)
 else:
  assert o.net and o.smt
  for p in (o.stage,o.net,o.smt):p.mkdir()
  runpy.run_path(str(OLD/'stage.py'),run_name='frozen_prior_dynamic_state')['stage'](o.stage,o.net,o.smt,False)
 overlay(o.stage,o.record)
