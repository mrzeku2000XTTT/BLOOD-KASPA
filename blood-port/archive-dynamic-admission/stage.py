#!/usr/bin/env python3
"""Add only original archive post-receive gate to exact dynamic requester.
Prior actual transport sender unchanged. No candidate response bytes staged."""
from pathlib import Path
import argparse,hashlib,runpy,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;D=P/'archive-live-dynamic-receiver';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def exact(p,h):assert sha(p)==h,(p,sha(p));return p
def replace(s,a,b):assert s.count(a)==1,a;return s.replace(a,b)
def overlay(root,record=False):
 f=exact(root/'dynamic-receiver/entry.blood','2b058803d493d62e07657fec01ae7b6e3052eb7801a48402eee7ce767fe73c2b');s=f.read_text();s=replace(s,'priv fn run(p:u16,path:str,mode:str)->u8','priv fn run(p:u16,path:str,mode:str,supplement:str)->u8');s=replace(s,'archiveStateApplied=false PID ${std.sys.Process.pid()}\\n")?;0','archiveStateApplied=false PID ${std.sys.Process.pid()}\\n")?;final_archive(l,a,raw.view_of(),supplement)?');s=replace(s,'let .Some(mode)=std.sys.Env.arg(2) else{return 3};if std.sys.Env.arg(3).is_some()','let .Some(mode)=std.sys.Env.arg(2) else{return 3};let .Some(supplement)=std.sys.Env.arg(3) else{return 3};if std.sys.Env.arg(4).is_some()');s=replace(s,'run(n,path,mode)?','run(n,path,mode,supplement)?');f.write_text(s)
 f=exact(root/'dynamic-receiver/package.blood','9662ff2c3ea509d1931d7f8460e34af4ad77a14645fdc4a62385264b8d981cf0');s=replace(f.read_text(),'Dep{name:"kaspa_utxo_state"}','Dep{name:"kaspa_utxo_state"},Dep{name:"kaspa_archive_context_windows"},Dep{name:"kaspa_archive_ordinary_replay_later"},Dep{name:"kaspa_archive_history_bridge"}');f.write_text(s)
 for n in ('admission.blood','post_receive.blood','controls.blood'):shutil.copyfile(H/n,root/'dynamic-receiver'/n)
 txt=''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file());out=H/'STAGED-SHA256.txt'
 if record:out.write_text(txt)
 else:assert out.read_text()==txt,'staged mismatch'
 print(len(txt.splitlines()),'exact staged dynamic archive admission source files')
def stage(root,net,smt,record=False):
 m=exact(D/'PACKAGE-SHA256.txt','6c95f85eda7cfa874050067e5dca99e9c2b65860253e9275d7014aaa28ca1341')
 for l in m.read_text().splitlines():d,f=l.split('  ');exact(D/f,d)
 exact(D/'STAGED-SHA256.txt','e57f23459da4f0328499b8a7b430dc0814e19284d35194dfc51cdc9abb7cae4e')
 v=runpy.run_path(str(D/'stage.py'),run_name='frozen_dynamic_receiver');v['sources'](False);v['stage'](root,net,smt,False);overlay(root,record)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--net',type=Path);a.add_argument('--smt',type=Path);a.add_argument('--base',type=Path);a.add_argument('--record',action='store_true');o=a.parse_args()
 if o.base:
  exact(D/'STAGED-SHA256.txt','e57f23459da4f0328499b8a7b430dc0814e19284d35194dfc51cdc9abb7cae4e');txt=''.join(f'{sha(p)}  {p.relative_to(o.base)}\n'for p in sorted(o.base.rglob('*'))if p.is_file());assert txt==(D/'STAGED-SHA256.txt').read_text();shutil.copytree(o.base,o.stage);overlay(o.stage,o.record)
 else:
  assert o.net and o.smt
  for p in (o.stage,o.net,o.smt):p.mkdir()
  stage(o.stage,o.net,o.smt,o.record)
