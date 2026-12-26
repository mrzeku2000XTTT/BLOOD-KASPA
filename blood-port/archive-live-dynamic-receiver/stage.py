#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,runpy,shutil,sys,argparse
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent;L=P/'archive-live-locator-peer';B=P/'archive-live-on-demand-peer';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def replace(s,a,b):assert s.count(a)==1,a;return s.replace(a,b)
def sources(write=False):
 assert sha(L/'PACKAGE-SHA256.txt')=='545a691a7c45f0087bce3fa5e3af675a95c82603dd2669cd276a12b63558c4f1'
 for line in (L/'PACKAGE-SHA256.txt').read_text().splitlines():h,n=line.split('  ');assert sha(L/n)==h,n
 fs=[L/n for n in ('PACKAGE-SHA256.txt','SOURCE-SHA256.txt','STAGED-SHA256.txt','ACTUAL-LOCATORS.json','VERIFICATION.json','stage.py','FIXTURES.json')]+[B/n for n in ('PACKAGE-SHA256.txt','verify.py','verify_live.py','generate.py','app/peer_service.blood','common/wire.blood')]+[P/'genesis-coinbase-archive-extended/replay.blood',P/'genesis-coinbase-archive-extended/archive_ids.blood',P/'genesis-coinbase-archive-extended/source-receipt.json',P/'genesis-bootstrap/bootstrap.blood',P/'archive-ibd-witness-loopback/FIXTURES.json',P/'archive-live-smt-ibd-state-loopback/ACTUAL-LIVE-SMT-STATE-IBD.json',P/'archive-live-smt-depth-virtual/VERIFICATION.json',U/'protocol/flows/src/ibd/negotiate.rs',U/'protocol/flows/src/v10/blockrelay/flow.rs',U/'protocol/p2p/proto/messages.proto',U/'protocol/p2p/proto/p2p.proto',U/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz']
 text=''.join(f'{sha(p)}  {p.relative_to(U)}\n'for p in sorted(fs));f=D/'SOURCE-SHA256.txt'
 if write:f.write_text(text)
 else:assert f.read_text()==text
 print(len(fs),'exact prior locator/source/local-prefix primary source pins',flush=True)
def stage(root,net,smt,write=False):
 m=runpy.run_path(str(L/'stage.py'),run_name='frozen_locator_stage');m['sources'](False);m['stage'](root,net,smt,False)
 # Same sender, no new producer/response fixture. New bounded request cap
 # needed for 14 real missing-body batches. Four isolated negative-only
 # post-validation corruptions to exercise receiving-side refusal.
 f=root/'on-demand-wire/wire.blood';s=f.read_text();s=replace(s,'MAX_REQUESTS:u64=24','MAX_REQUESTS:u64=40');f.write_text(s)
 f=root/'smt-live-client/peer_service.blood';s=f.read_text();s=replace(s,'ONDEMAND_CONNECTIONS:u64=11','ONDEMAND_CONNECTIONS:u64=5');s=replace(s,'wall:i64,started:bool=false','wall:i64,mode:u64=0,tampered:bool=false,started:bool=false')
 s=replace(s,'for p in result{call.send_message(p.clone())?;h.responses.push(p.clone())}', '''for p in result{
  let out=p.clone();let .Some(e)=kaspa.archive_on_demand.decode(p) else{fail grpc.Status.internal("archive reply decode")}
  if !h.tampered&&((h.mode==1&&e.payload_field==54)||(h.mode==2&&e.payload_field==54)||(h.mode==3&&e.payload_field==41)||(h.mode==4&&e.payload_field==2)){
   let payload=if h.mode==2{let .Some(b)=kaspa.archive_on_demand.encode_locator([Vec.filled(32,255u8),Vec.filled(32,254u8)]) else{fail grpc.Status.internal("negative fixture")};b}else{e.payload.clone()}
   let route=if h.mode==2{0u32}else if h.mode==4{e.response_id+1}else{901u32}
   let .Some(b)=kaspa.archive_on_demand.encode(e.payload_field,0,route,payload) else{fail grpc.Status.internal("negative fixture encode")};out=move b;h.tampered=true
   call.send_message(out.clone())?;h.responses.push(out.clone());break
  }
  call.send_message(out.clone())?;h.responses.push(out.clone())
 }''')
 s=replace(s,'.Some(20000000000)','.Some(90000000000)');s=replace(s,'wall:std.sys.Clock.wall().ns/1000000},grpc.EnvelopeLimits','wall:std.sys.Clock.wall().ns/1000000,mode:k},grpc.EnvelopeLimits');s=replace(s,'std.sys.Clock.now()-start<30000000000','std.sys.Clock.now()-start<90000000000');f.write_text(s)
 shutil.copytree(D/'receiver',root/'dynamic-receiver');w=root/'workspace.blood';members=json.loads(w.read_text().split('members:',1)[1].split(',toolchain:',1)[0]);members.append('dynamic-receiver');w.write_text('Workspace{members:'+json.dumps(members)+',toolchain:"0.0.22"}\n')
 text=''.join(f'{sha(f)}  {f.relative_to(root)}\n'for f in sorted(root.rglob('*'))if f.is_file());out=D/'STAGED-SHA256.txt'
 if write:out.write_text(text)
 else:assert out.read_text()==text
 print(len(text.splitlines()),'exact dynamic original ancestry receiver staged sources',flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--net',type=Path,required=True);a.add_argument('--smt',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();sources(o.write_pins);[p.mkdir(parents=True)for p in (o.stage,o.net,o.smt)];stage(o.stage,o.net,o.smt,o.write_pins)
