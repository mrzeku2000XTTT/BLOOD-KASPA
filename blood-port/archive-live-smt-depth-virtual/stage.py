#!/usr/bin/env python3
"""Exact frozen SMT live graph, add already verified depth + actual virtual path."""
from pathlib import Path
import hashlib,runpy,shutil,argparse,sys
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
L=P/'archive-live-smt-ibd-state-loopback';D=P/'archive-live-contextual-depth';DEP=P/'archive-contextual-depth-pruning'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def exact(p,d):assert sha(p)==d,(p,sha(p));return p
def replace(s,a,b):assert s.count(a)==1,a;return s.replace(a,b)
def manifest(p,d):
 exact(p,d)
 for line in p.read_text().splitlines():
  h,n=line.split('  ');exact(p.parent/n,h)
def stage(root,net,smt,write=False):
 manifest(L/'PACKAGE-SHA256.txt','25a093cf07f964765e67613b2d300fe9829215a958b1188c6de3db84e10024a5')
 manifest(D/'SOURCE-SHA256.txt','0368a2257bd674bd744153cf3dad71829a1a32d5a62980494b89a7c6e70e8636')
 manifest(DEP/'SOURCE-SHA256.txt','6518793498503b0a98e7d4e0011540d9fad58c9a60e19704c0db95673d849885')
 m=runpy.run_path(str(L/'stage.py'),run_name='frozen_smt_stage');m['sources'](False);m['stage'](root,net,smt,False)
 scaled=root/'scaled'
 for src,dst in [(DEP/'depth.blood','depth.blood'),(D/'range.blood','depth_range.blood'),(D/'controls.blood','depth_range_tests.blood'),
  (P/'scalable-pruning-proof-context/current_fixture.blood','current_fixture.blood'),(H/'virtual_source.blood','virtual_source.blood')]:
  target=scaled/dst
  if target.exists():assert target.read_bytes()==src.read_bytes()
  else:shutil.copyfile(src,target)
 c=root/'complete';p=exact(c/'complete.blood','23b5e68635ac678698ba6eb9759e6bb0a2f59067b94eefcb7c2977cee96fea0f');s=p.read_text()
 # Retain—not recreate—the already sealed archived original History from
 # existing proof-backed full body replay. No duplicate ordinary replay.
 s=replace(s,'pub struct Complete{priv range:kaspa.archive_shards.IbdRange,priv report:Report}','pub struct Complete{priv range:kaspa.archive_shards.IbdRange,priv report:Report,priv history:kaspa.archive_history.History}')
 s=replace(s,' .Ok(Complete{range:move range,report:Report{',' .Ok(Complete{range:move range,history:kaspa.archive_ibd_gate.verified_history(p),report:Report{')
 p.write_text(s)
 # Exact previously independently verified contextual gate; retain its
 # already checked opaque depth range for virtual path inspection.
 s=(D/'depth_live_gate.blood').read_text()
 s=replace(s,'pub struct LiveDepthResult{pub state:str,pub depth:str}','pub struct LiveDepthResult{pub state:str,pub depth:str,pub sink:str}\npriv struct DepthJoin{text:str,checked:kaspa.scalable_proof.RangeDepthReview}')
 s=replace(s,'source:[u8])->Result<str,Error>','source:[u8])->Result<DepthJoin,Error>')
 s=replace(s,' .Ok(text)',' .Ok(DepthJoin{text:text,checked:move k})')
 (c/'depth_live_gate.blood').write_text(s);shutil.copyfile(H/'virtual.blood',c/'archive_virtual.blood')
 p=exact(c/'state_handoff.blood','0b9b6112e5360a94469ba055127f69433d7b6ab3d86c792bfe46410767d6c6b1');s=p.read_text()
 s=replace(s,'paths:LivePaths)->Result<str,Error>','paths:LivePaths)->Result<LiveDepthResult,Error>')
 s=replace(s,' let s=run_state(paths.state,c)?',' let depth=depth_live_join(c,whole,v,r,source)?\n let sink=archive_virtual_join(c,depth.checked)?\n let s=run_state(paths.state,c)?')
 s=replace(s,' .Ok(json_state(c,state_json(d),"none"))',' .Ok(LiveDepthResult{state:json_state(c,state_json(d),"none"),depth:depth.text,sink:sink})')
 p.write_text(s)
 # The existing SMT handoff checks actual raw KIP21 proof and projects
 # exactly 456 old frames before invoking the now mandatory additional gates.
 p=exact(c/'smt_state_handoff.blood','a407298b2c4b9ad2c5c181a2b0a3d05c9f9ad384a51b5af4ad45af8b5ebb81e6');s=p.read_text()
 s=replace(s,'paths:LivePaths)->Result<str,Error>','paths:LivePaths)->Result<LiveDepthResult,Error>')
 p.write_text(s)
 p=exact(root/'smt-live-client/client.blood','731874e1318e0dbd59615346df14d1b7b0fd944c9860d137b52cee56da17338a');s=p.read_text()
 s=replace(s,'    mark("LIVE STATE ${j}\\n")?','    mark("LIVE DEPTH ${j.depth}\\n")?\n    mark("LIVE VIRTUAL ${j.sink}\\n")?\n    mark("LIVE STATE ${j.state}\\n")?')
 p.write_text(s)
 txt=''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file());f=H/'STAGED-SHA256.txt'
 if write:f.write_text(txt)
 else:assert f.read_text()==txt,'stage mismatch'
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--network-stage',type=Path,required=True);a.add_argument('--smt-stage',type=Path,required=True);a.add_argument('--record',action='store_true');o=a.parse_args()
 o.stage.mkdir();o.network_stage.mkdir();o.smt_stage.mkdir();stage(o.stage,o.network_stage,o.smt_stage,o.record)
