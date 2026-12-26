#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,sys,runpy,shutil
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent;L=P/'archive-live-dynamic-receiver';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def replace(s,a,b):
 assert s.count(a)==1,a;return s.replace(a,b)
def sources(write=False):
 assert sha(L/'PACKAGE-SHA256.txt')=='6c95f85eda7cfa874050067e5dca99e9c2b65860253e9275d7014aaa28ca1341'
 for line in (L/'PACKAGE-SHA256.txt').read_text().splitlines():h,n=line.split('  ');assert sha(L/n)==h,n
 fs=[L/n for n in ('PACKAGE-SHA256.txt','SOURCE-SHA256.txt','STAGED-SHA256.txt','ACTUAL-DYNAMIC.json','VERIFICATION.json','stage.py','FIXTURES.json','generate.py','receiver/local.blood','receiver/entry.blood','receiver/graph.blood','receiver/package.blood')]+[P/'archive-live-on-demand-peer'/n for n in ('PACKAGE-SHA256.txt','verify_live.py','verify.py','app/peer_service.blood')]+[U/'protocol/flows/src/v10/blockrelay/flow.rs',U/'protocol/flows/src/ibd/negotiate.rs',U/'protocol/p2p/proto/messages.proto',U/'protocol/p2p/proto/p2p.proto']
 text=''.join(f'{sha(p)}  {p.relative_to(U)}\n'for p in sorted(fs));out=D/'SOURCE-SHA256.txt'
 if write:out.write_text(text)
 else:assert out.read_text()==text
 print(len(fs),'source pins incl previous actual acquisition and exact original protocol',flush=True)
def stage(root,net,smt,write=False):
 m=runpy.run_path(str(L/'stage.py'),run_name='frozen_dynamic_stage');m['sources'](False);m['stage'](root,net,smt,False)
 f=root/'dynamic-receiver/entry.blood';s=f.read_text();s=s[:s.index('pub fn main(')];f.write_text(s)
 f=root/'dynamic-receiver/package.blood';s=f.read_text();s=replace(s,'Dep{name:"kaspa_peer_handshake"}','Dep{name:"kaspa_peer_handshake"},Dep{name:"kaspa_p2p_keepalive"}');f.write_text(s)
 for n in ('cache.blood','reconnect.blood','cache_tests.blood'):shutil.copyfile(D/'receiver'/n,root/'dynamic-receiver'/n)
 f=root/'smt-live-client/peer_service.blood';s=f.read_text();s=replace(s,'ONDEMAND_CONNECTIONS:u64=5','ONDEMAND_CONNECTIONS:u64=8');s=replace(s,'mode:u64=0,tampered:bool=false','mode:u64=0,challenge:u64=0,bodies_sent:u64=0,interrupted:bool=false,tampered:bool=false,cached:Option<Vec<u8>>=.None')
 assert s.count('kaspa.archive_on_demand.CHALLENGE')==2;s=s.replace('kaspa.archive_on_demand.CHALLENGE','h.challenge')
 a=s.index(' for p in result{');b=s.index('\n}\npriv fn wait_peer',a)
 s=s[:a]+''' for p in result{
  let out=p.clone();let .Some(e)=kaspa.archive_on_demand.decode(p) else{fail grpc.Status.internal("archive response decode")}
  // Negative-only lab transport faults, after the original sealed archive
  // reader has independently generated the legitimate exact response.
  if e.payload_field==2{
   h.bodies_sent+=1
   if !h.tampered&&h.mode==3{
    if e.response_id<3{fail grpc.Status.internal("stale route lab bounds")};let .Some(w)=kaspa.archive_on_demand.encode(2,0,e.response_id-2,e.payload) else{fail grpc.Status.internal("stale route lab encode")};out=move w;h.tampered=true
   }else if !h.tampered&&h.mode==5{
    let .Some(previous)=h.cached else{fail grpc.Status.internal("no observed prior body")};let .Some(old)=kaspa.archive_on_demand.decode(previous) else{fail grpc.Status.internal("prior body decode")};if old.payload_field!=2{fail grpc.Status.internal("prior body field")}
    let .Some(w)=kaspa.archive_on_demand.encode(2,0,e.response_id,old.payload) else{fail grpc.Status.internal("duplicate lab encode")};out=move w;h.tampered=true
   }
  }
  call.send_message(out.clone())?;h.responses.push(out.clone())
  if e.payload_field==2{
   if (h.mode==0||h.mode==2||h.mode==4||h.mode==6||h.mode==7)&&h.bodies_sent==11{h.interrupted=true;fail grpc.Status.unavailable("isolated archive transport interruption")}
   if h.tampered{break}
  }
 }'''+s[b:]
 s=replace(s,'OnDemandStatus{pong:bool,rejected:bool,idle:bool,requests:', 'OnDemandStatus{pong:bool,rejected:bool,idle:bool,interrupted:bool,requests:')
 s=replace(s,'for k in 0..ONDEMAND_CONNECTIONS{','let cached:Option<Vec<u8>>=.None\n for k in 0..ONDEMAND_CONNECTIONS{')
 s=replace(s,'mode:k},grpc.EnvelopeLimits','mode:k,challenge:kaspa.archive_on_demand.CHALLENGE+k+1,cached:cached.clone()},grpc.EnvelopeLimits')
 s=replace(s,'idle:kaspa.archive_complete.peer_read_idle(h.session),requests:', 'idle:kaspa.archive_complete.peer_read_idle(h.session),interrupted:h.interrupted,requests:')
 s=replace(s,'  for i in 0..r.requests.len()','  if r.interrupted{if r.responses.len()==0{return 2};cached=.Some(r.responses[r.responses.len()-1].clone())}\n  for i in 0..r.requests.len()')
 s=replace(s,'pong=true rejected=${r.rejected} idle=${r.idle}','pong=true challenge=${kaspa.archive_on_demand.CHALLENGE+k+1} interrupted=${r.interrupted} rejected=${r.rejected} idle=${r.idle}')
 f.write_text(s)
 text=''.join(f'{sha(f)}  {f.relative_to(root)}\n'for f in sorted(root.rglob('*'))if f.is_file());out=D/'STAGED-SHA256.txt'
 if write:out.write_text(text)
 else:assert out.read_text()==text
 print(len(text.splitlines()),'exact staged native reconnect canonical sources',flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--net',type=Path,required=True);a.add_argument('--smt',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();sources(o.write_pins);[p.mkdir(parents=True)for p in (o.stage,o.net,o.smt)];stage(o.stage,o.net,o.smt,o.write_pins)
