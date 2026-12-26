#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,sys,runpy,shutil
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent;R=P/'archive-live-dynamic-reconnect';J=P/'archive-dynamic-candidate-journal';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def sources(write=False):
 fs=[]
 for a,pin in ((R,'672734d24dd2a93dc71b6888e1f518b5b7ea9c93c4fc0a2f59d135d5ff445186'),(J,'24772198bfae5db88b7293e9dab6b0a625d4f2a7799473a2e13c3608215bc3ae')):
  assert sha(a/'PACKAGE-SHA256.txt')==pin;fs.append(a/'PACKAGE-SHA256.txt')
  for line in (a/'PACKAGE-SHA256.txt').read_text().splitlines():h,n=line.split('  ');p=a/n;assert sha(p)==h,n;fs.append(p)
 text=''.join(f'{sha(p)}  {p.relative_to(U)}\n'for p in sorted(fs));f=D/'SOURCE-SHA256.txt'
 if write:f.write_text(text)
 else:assert f.read_text()==text
 print(len(fs),'exact prior frozen recorded journal and actual reconnect source/receipt pins',flush=True)
def stage(root,net,smt,write=False):
 m=runpy.run_path(str(R/'stage.py'),run_name='frozen_reconnect_stage');m['sources'](False);m['stage'](root,net,smt,False)
 r=root/'dynamic-receiver'
 for n in ('replay.blood','disk.blood'):shutil.copyfile(J/n,r/n)
 f=r/'reconnect.blood';s=f.read_text();s=s[:s.index('priv fn reconnect_run(')];f.write_text(s)
 for n in ("restart.blood","restart_tests.blood"):shutil.copyfile(D/"receiver"/n,r/n)
 text=''.join(f'{sha(f)}  {f.relative_to(root)}\n'for f in sorted(root.rglob('*'))if f.is_file());out=D/'STAGED-SHA256.txt'
 if write:out.write_text(text)
 else:assert out.read_text()==text
 print(len(text.splitlines()),'exact process-restart native staged sources',flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--net',type=Path,required=True);a.add_argument('--smt',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();sources(o.write_pins);[p.mkdir(parents=True)for p in (o.stage,o.net,o.smt)];stage(o.stage,o.net,o.smt,o.write_pins)
