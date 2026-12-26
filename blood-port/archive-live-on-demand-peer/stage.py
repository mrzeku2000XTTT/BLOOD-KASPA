#!/usr/bin/env python3
from pathlib import Path
import argparse,sys,hashlib,runpy,json,shutil
D=Path(__file__).resolve().parent;P=D.parent;L=P/'archive-live-smt-depth-virtual';S=P/'archive-live-smt-ibd-state-loopback';U=P.parent;sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def replace(s,a,b):assert s.count(a)==1,a;return s.replace(a,b)
def sources(write=False):
 # The prior depth stage independently verifies its lower exact source ledgers.
 fs=[L/n for n in ('SOURCE-SHA256.txt','STAGED-SHA256.txt','VERIFICATION.json','stage.py','virtual.blood','virtual_source.blood','virtual-source-receipt.json')]+[S/n for n in ('PACKAGE-SHA256.txt','ACTUAL-LIVE-SMT-STATE-IBD.json','VERIFICATION.json','stage.py','generate.py')]+[P/'archive-history-bridge/bridge.blood',P/'archive-compact-pruning-proof-wire/compact.blood',P/'archive-live-contextual-depth/range.blood',P/'archive-live-contextual-depth/source-receipt.json',P/'archive-ibd-witness-loopback/FIXTURES.json',P/'archive-ibd-witness-loopback/generate.py',P/'peer-block-body-transport/body/wire.blood',P/'peer-sync-messages/package.blood',P/'peer-sync-messages/payload.blood',P/'archive-live-state-rpc-loopback/verify_live.py',P/'archive-one-stream-checkpoint-recovery/oracle.py',P/'archive-one-stream-checkpoint-recovery/oracle.json',U/'protocol/p2p/proto/p2p.proto',U/'protocol/p2p/proto/messages.proto',U/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz']
 text=''.join(f'{sha(f)}  {f.relative_to(U)}\n'for f in sorted(fs));out=D/'SOURCE-SHA256.txt'
 if write:out.write_text(text)
 else:assert text==out.read_text()
 print(len(fs),'exact preceding depth/virtual, state, wire and original-source pins',flush=True)
def add_dep(p,names):
 s=p.read_text().strip();assert s.endswith(']}');p.write_text(s[:-2]+''.join(',Dep{name:"'+n+'"}'for n in names if 'name:"'+n+'"' not in s)+']}\n')
def stage(root,net,smt,write=False):
 m=runpy.run_path(str(L/'stage.py'),run_name='old_depth_virtual');m['stage'](root,net,smt,False)
 c=root/'complete';f=c/'state_handoff.blood';s=f.read_text()
 sig='pub fn apply_live(r:kaspa.archive_complete_ibd.Review,raw:[u8],source:[u8],plan:[u8],local:[u8],paths:LivePaths)->Result<LiveDepthResult,Error> needs {std.sys.Fs}'
 s=replace(s,sig,sig.replace('pub fn apply_live','priv fn apply_live_checked').replace('Result<LiveDepthResult,Error>','Result<LivePeerApplied,Error>'))
 s=replace(s,'.Ok(LiveDepthResult{state:json_state(c,state_json(d),"none"),depth:depth.text,sink:sink})','let text=LiveDepthResult{state:json_state(c,state_json(d),"none"),depth:depth.text,sink:sink}\n .Ok(LivePeerApplied{complete:move c,anchor:anchor,depth:depth.checked,state:move d,result:move text})')
 s+='\n'+sig+'{let a=apply_live_checked(r,raw,source,plan,local,paths)?;.Ok(a.result)}\n';f.write_text(s)
 f=c/'smt_state_handoff.blood';s=f.read_text();sig='pub fn apply_live_smt(r:kaspa.archive_smt_complete.Review,raw:[u8],source:[u8],plan:[u8],local:[u8],paths:LivePaths)->Result<LiveDepthResult,Error> needs {std.sys.Fs}'
 s=replace(s,sig,sig.replace('pub fn apply_live_smt','priv fn apply_live_smt_checked').replace('Result<LiveDepthResult,Error>','Result<LivePeerApplied,Error>'))
 s=replace(s,'apply_live(kaspa.archive_smt_complete.prior_review(r),proj,source,plan,local,paths)','apply_live_checked(kaspa.archive_smt_complete.prior_review(r),proj,source,plan,local,paths)');s+='\n'+sig+'{let a=apply_live_smt_checked(r,raw,source,plan,local,paths)?;.Ok(a.result)}\n';f.write_text(s)
 for n in ('peer_view','on_demand'):shutil.copyfile(D/'app'/(n+'.blood'),c/(n+'.blood'))
 shutil.copyfile(D/'app/range_order.blood',root/'scaled/range_order.blood')
 add_dep(c/'package.blood',['kaspa_archive_on_demand_wire','kaspa_peer_sync_messages','kaspa_header_parser','kaspa_peer_header_transport'])
 client=root/'smt-live-client';f=client/'client.blood';s=f.read_text()
 s=replace(s,'let x=kaspa.archive_complete.apply_live_smt(r.review,r.raw,a,b,local,','let x=kaspa.archive_complete.apply_live_smt_peer(r.review,r.raw,a,b,local,')
 s=replace(s,'let .Ok(j)=x else{std.sys.Stdio.eprintln("native live archive state handoff refused");return 2}','let .Ok(service)=x else{std.sys.Stdio.eprintln("native live archive state handoff refused");return 2};let j=kaspa.archive_complete.peer_service_result(service)')
 s=replace(s,'mark("LIVE STATE COMMITTED SAME PID ${std.sys.Process.pid()}\\n")?;0','mark("LIVE STATE COMMITTED SAME PID ${std.sys.Process.pid()}\\n")?;serve_on_demand(service)?');f.write_text(s)
 add_dep(client/'package.blood',['kaspa_archive_on_demand_wire']);shutil.copyfile(D/'app/peer_service.blood',client/'peer_service.blood')
 shutil.copytree(D/'common',root/'on-demand-wire');shutil.copytree(D/'requester',root/'on-demand-client');w=root/'workspace.blood';members=json.loads(w.read_text().split('members:',1)[1].split(',toolchain:',1)[0]);sync=root/'on-demand-sync';sync.mkdir();[shutil.copyfile(P/'peer-sync-messages'/n,sync/n)for n in ('package.blood','payload.blood')];members+=['on-demand-wire','on-demand-client','on-demand-sync'];w.write_text('Workspace{members:'+json.dumps(members)+',toolchain:"0.0.22"}\n')
 text=''.join(f'{sha(f)}  {f.relative_to(root)}\n'for f in sorted(root.rglob('*'))if f.is_file());out=D/'STAGED-SHA256.txt'
 if write:out.write_text(text)
 else:assert out.read_text()==text
 print(len(text.splitlines()),'exact staged original depth/virtual+on-demand peer source files',flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--net',type=Path,required=True);a.add_argument('--smt',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();sources(o.write_pins);[p.mkdir(parents=True)for p in (o.stage,o.net,o.smt)];stage(o.stage,o.net,o.smt,o.write_pins)
