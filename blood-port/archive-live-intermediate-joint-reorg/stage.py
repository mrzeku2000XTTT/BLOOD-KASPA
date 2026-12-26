#!/usr/bin/env python3
"""Add one joint scope4 publication to the exact prior archived milestone graph."""
from pathlib import Path
import argparse,hashlib,runpy,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-live-intermediate-reorg';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def replace(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def stage(root,net,smt,record=False):
 for line in (H/'SOURCE-SHA256.txt').read_text().splitlines():
  d,n=line.split('  ');assert sha(P/n)==d,n
 m=runpy.run_path(str(OLD/'stage.py'),run_name='frozen_milestones_stage');m['stage'](root,net,smt,False)
 shutil.copyfile(H/'joint.blood',root/'shards/joint_milestones.blood')
 shutil.copyfile(H/'live_joint.blood',root/'complete/live_route.blood')
 c=root/'complete/state_handoff.blood';s=c.read_text();s=replace(s,'pause_reorg:bool','pause_reorg:u8');c.write_text(s)
 c=root/'smt-live-client/client.blood';s=c.read_text();s=replace(s,'pause_reorg:bool','pause_reorg:u8')
 s=replace(s,'let opt=std.sys.Env.arg(10);let pause=opt==.Some("--pause-reorg")','let opt=std.sys.Env.arg(10);let pause=if opt==.Some("--pause-reorg"){1u8}else if opt==.Some("--pause-reorg-complete"){2u8}else{0u8}')
 s=replace(s,'(opt.is_some()&&!pause)||(pause&&mode!="full")','(opt.is_some()&&pause==0)||(pause>0&&mode!="full")');c.write_text(s)
 text=''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in sorted(root.rglob('*'))if x.is_file());f=H/'STAGED-SHA256.txt'
 if record:f.write_text(text)
 else:assert f.read_text()==text
 print('exact existing scope4 + single joint pointer and map pages',len(text.splitlines()),'staged sources',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--network-stage',type=Path,required=True);p.add_argument('--smt-stage',type=Path,required=True);p.add_argument('--record',action='store_true');a=p.parse_args()
 for q in (a.stage,a.network_stage,a.smt_stage):q.mkdir(parents=True)
 stage(a.stage,a.network_stage,a.smt_stage,a.record)
