#!/usr/bin/env python3
"""Narrow additive scope4 adapter in exact frozen SMT/depth/virtual graph."""
from pathlib import Path
import hashlib,runpy,shutil,argparse,sys
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
B=P/'archive-live-smt-depth-virtual'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def exact(p,d):assert sha(p)==d,(p,sha(p));return p
def replace(s,a,b):assert s.count(a)==1,a;return s.replace(a,b)
def stage(root,net,smt,write=False):
 p=exact(B/'SOURCE-SHA256.txt','91e3c87dc39e057099a998ce5a8736c9eee4e038ce5ecaa83ea9f7caff591467')
 for l in p.read_text().splitlines():
  h,n=l.split('  ');exact(B/n,h)
 m=runpy.run_path(str(B/'stage.py'),run_name='frozen_smt_depth_virtual_stage');m['stage'](root,net,smt,False)
 # Preserve old scope1/2/3 marker formats and all prior guards. Scope4 is
 # only fixed ordered archive milestone route with exact revision/row.
 p=exact(root/'shards/shards.blood','794037f1c0aca889fb5825eddfcd35aa19efab94f43a3f9db22bd8551460b341');s=p.read_text()
 old='(scope!=1&&scope!=2&&scope!=3)||(scope==3&&row!=206&&row!=320)||count>MAX_ROWS'
 new='(scope!=1&&scope!=2&&scope!=3&&scope!=4)||(scope==3&&row!=206&&row!=320)||(scope==4&&!((rev==0&&row==206)||(rev==1&&row==256)||(rev==2&&row==257)||(rev==3&&row==319)||(rev==4&&row==320)))||count>MAX_ROWS'
 s=replace(s,old,new)
 old='        if w.scope==3&&!((w.row==206&&next.row==320)||(w.row==320&&next.row==206)){return .Err(.Authority)}'
 s=replace(s,old,old+'\n        if w.scope==4&&!((w.row==206&&next.row==256)||(w.row==256&&next.row==257)||(w.row==257&&next.row==319)||(w.row==319&&next.row==320)){return .Err(.Authority)}')
 s=replace(s,'}else if old.is_some(){return .Err(.Authority)}','}else if old.is_some()||(next.scope==4&&next.row!=206){return .Err(.Authority)}')
 p.write_text(s);shutil.copyfile(H/'milestones.blood',root/'shards/milestones.blood');shutil.copyfile(H/'controls.blood',root/'shards/milestones_tests.blood')
 c=root/'complete'
 p=exact(c/'complete.blood','5d4c1944586807d52dc25ae8f16830a6eeec46f40baf2cf2cd1fbbcdc04c3112');s=p.read_text()
 s=replace(s,'priv history:kaspa.archive_history.History}','priv history:kaspa.archive_history.History,priv body:kaspa.archive_ibd_gate.Proof}')
 s=replace(s,'history:kaspa.archive_ibd_gate.verified_history(p),report:','history:kaspa.archive_ibd_gate.verified_history(p),body:p.clone(),report:')
 p.write_text(s)
 # Preserve the identical prior virtual calculation and report string;
 # retain an opaque checked result for the private milestone writer.
 p=exact(c/'archive_virtual.blood','1371b89664f1d2c617c49f3d3c4e69f07b05d7789dae5caa4d439305ad430754');s=p.read_text()
 s=replace(s,'priv fn archive_virtual_join(c:Complete,k:kaspa.scalable_proof.RangeDepthReview)->Result<str,Error>{','priv struct VirtualJoin{text:str,identity:Vec<u8>,pin:Vec<u8>}\npriv fn archive_virtual_join(c:Complete,k:kaspa.scalable_proof.RangeDepthReview)->Result<VirtualJoin,Error>{')
 a,b=s.rsplit('\n .Ok("',1);assert b.endswith('")\n}\n')
 s=a+'\n let text="'+b[:-4]+'\n .Ok(VirtualJoin{text:text,identity:sha(id),pin:digest})\n}\n';p.write_text(s)
 shutil.copyfile(H/'live_route.blood',c/'live_route.blood')
 p=exact(c/'depth_live_gate.blood','683d52654f1cc8917ba41f343663e8665d0dd55882850c884be6f6d9a8bbeafb');s=p.read_text()
 s=replace(s,'pub struct LiveDepthResult{pub state:str,pub depth:str,pub sink:str}','pub struct LiveDepthResult{pub state:str,pub depth:str,pub sink:str,pub milestones:str}')
 p.write_text(s)
 p=exact(c/'state_handoff.blood','130bf53737294fc0c9b7fd81970eec1d50e0f8a36d233b262379598bb409c6ce');s=p.read_text()
 s=replace(s,'pub struct LivePaths{pub proof:str,pub state:str}','pub struct LivePaths{pub proof:str,pub state:str,pub pause_reorg:bool}')
 s=replace(s,'Result<LiveDepthResult,Error> needs {std.sys.Fs}','Result<LiveDepthResult,Error> needs {std.sys.Fs,std.sys.Stdio}')
 old=s[s.index(' let s=run_state(paths.state,c)?'):s.index('\n}',s.index(' let s=run_state(paths.state,c)?'))]
 new=' let result=run_virtual_milestones(paths.state,c,sink,paths.pause_reorg)?\n .Ok(LiveDepthResult{state:json_state(c,milestone_state_json(result.state),"none"),depth:depth.text,sink:sink.text,milestones:result.report})'
 s=replace(s,old,new);p.write_text(s)
 p=exact(c/'smt_state_handoff.blood','630911966105006d66cb4a452eb08c09324d44f252b0aee8354904f052beecfe');s=p.read_text()
 s=replace(s,'Result<LiveDepthResult,Error> needs {std.sys.Fs}','Result<LiveDepthResult,Error> needs {std.sys.Fs,std.sys.Stdio}');p.write_text(s)
 p=exact(root/'smt-live-client/client.blood','595f4137ab191c19efac9ffeea3ee58b9f9ef711a981d065279d28d62f8496d3');s=p.read_text()
 s=replace(s,'state_prefix:str}','state_prefix:str,pause_reorg:bool}')
 s=replace(s,'state:files.state_prefix.clone()})','state:files.state_prefix.clone(),pause_reorg:files.pause_reorg})')
 s=replace(s,'    mark("LIVE VIRTUAL ${j.sink}\\n")?','    mark("LIVE VIRTUAL ${j.sink}\\n")?\n    mark("LIVE MILESTONES ${j.milestones}\\n")?')
 old='    if std.sys.Env.arg(9)!=.Some("--archive-skip-pow-only")||std.sys.Env.arg(10).is_some()||(mode!="full"&&mode!="skip"&&mode!="wrongpoint"&&mode!="tamper"){return 3}'
 new='    let opt=std.sys.Env.arg(10);let pause=opt==.Some("--pause-reorg")\n    if std.sys.Env.arg(9)!=.Some("--archive-skip-pow-only")||std.sys.Env.arg(11).is_some()||(opt.is_some()&&!pause)||(pause&&mode!="full")||(mode!="full"&&mode!="skip"&&mode!="wrongpoint"&&mode!="tamper"){return 3}'
 s=replace(s,old,new)
 s=replace(s,'proof_prefix:pp,state_prefix:sp})','proof_prefix:pp,state_prefix:sp,pause_reorg:pause})')
 p.write_text(s)
 txt=''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in sorted(root.rglob('*'))if x.is_file());f=H/'STAGED-SHA256.txt'
 if write:f.write_text(txt)
 else:assert f.read_text()==txt,'staged manifest mismatch'
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--network-stage',type=Path,required=True);a.add_argument('--smt-stage',type=Path,required=True);a.add_argument('--record',action='store_true');o=a.parse_args();o.stage.mkdir();o.network_stage.mkdir();o.smt_stage.mkdir();stage(o.stage,o.network_stage,o.smt_stage,o.record)
