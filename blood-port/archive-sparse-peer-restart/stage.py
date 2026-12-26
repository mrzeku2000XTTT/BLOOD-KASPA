#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,runpy,shutil,sys
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent;S=P/'archive-parallel-peer-scheduler';J=P/'archive-dynamic-candidate-journal';A=P/'peer-discovery-reconnect-loopback';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def rep(s,a,b):assert s.count(a)==1,a;return s.replace(a,b)
def sources(write=False):
 fs=[]
 for a,pin in ((S,'73f5a14861cf6b26feff8aac2f3e9caab7923dc0ec870580dbfc197e19f2d681'),(J,'24772198bfae5db88b7293e9dab6b0a625d4f2a7799473a2e13c3608215bc3ae'),(A,'5f16d105809c711aa474ae98de8ebdb9703d58363a20a4beffe5da82a6f6bd2c')):
  assert sha(a/'PACKAGE-SHA256.txt')==pin;fs.append(a/'PACKAGE-SHA256.txt')
  for line in (a/'PACKAGE-SHA256.txt').read_text().splitlines():h,n=line.split('  ');p=a/n;assert sha(p)==h,n;fs.append(p)
 text=''.join(f'{sha(p)}  {p.relative_to(U)}\n'for p in sorted(fs));f=D/'SOURCE-SHA256.txt'
 if write:f.write_text(text)
 else:assert f.read_text()==text
 print(len(fs),'exact prior parallel scheduling, candidate journal, discovery pins',flush=True)
def stage(root,net,smt,write=False):
 m=runpy.run_path(str(S/'stage.py'),run_name='source_only_parallel_stage');m['sources'](False);m['stage'](root,net,smt,False)
 r=root/'dynamic-receiver'
 for n in ('replay.blood','disk.blood'):shutil.copyfile(J/n,r/n)
 for n in ('addresses.blood','discovery_wire.blood','discovery_server.blood','discovery_client.blood'):shutil.copyfile(A/'app'/n,r/n)
 for n in ('metadata.blood','sparse_record.blood','mixed.blood','sparse_tests.blood'):shutil.copyfile(D/'app'/n,r/n)
 shutil.copyfile(D/'app/client.blood',r/'sparse_client.blood')
 f=r/'client.blood';s=f.read_text();a=s.index('priv struct PairResult');b=s.index('priv fn open_pair_port',a);c=s.index('priv fn run_pair',b);f.write_text(s[:a]+s[b:c])
 f=r/'scheduler.blood';s=f.read_text();s=rep(s,'enum Retirement{Complete,Interrupted}','enum Retirement{Complete,Interrupted,Crash}');s=rep(s,'p.next_route<802||p.next_route>=834','((p.next_route<802||p.next_route>=834)&&(p.next_route<850||p.next_route>=882))');s=rep(s,'if outstanding(p)!=0||p.retry.is_some()','if p.next_route>=850||outstanding(p)!=0||p.retry.is_some()');f.write_text(s)
 # Exact earlier discovery metadata, independent exchanges in both processes.
 f=r/'discovery_client.blood';s=f.read_text();s=s[:s.index('priv fn discovery_run(')];s=rep(s,'namespace kaspa.archive_dynamic','namespace kaspa.archive_dynamic\npriv struct DiscoveryEvidence{manager:kaspa.peer_addresses.Manager,raw:Vec<u8>,nonce:u64}');s=s.replace('Result<kaspa.peer_addresses.Manager,kaspa.peer_addresses.Error>','Result<DiscoveryEvidence,kaspa.peer_addresses.Error>')
 s=rep(s,'if extra.is_some(){return .Err(.Terminal)};m','if extra.is_some(){return .Err(.Terminal)};let manager=m?;.Ok(DiscoveryEvidence{manager:manager,raw:response.clone(),nonce:k.nonce})');f.write_text(s)
 f=r/'discovery_server.blood';s=f.read_text();s=rep(s,'CASES:u64=13','CASES:u64=5');a=s.index('priv fn seed_response(');b=s.index('\npriv struct Handler',a)
 s=s[:a]+'''priv fn seed_response(k:u64,target:u16,other:u16)->Option<Vec<u8>>{
 let a=Address{timestamp_bits:0,ip:[127,0,0,1],port:target};let b=Address{timestamp_bits:0,ip:[127,0,0,1],port:other}
 if k<4{return wire_addresses([b,a])};if k==4{return wire_addresses([a.clone(),b,a])};.None
}'''+s[b:]
 s=rep(s,'priv fn serve(target:u16)','priv fn serve(target:u16,other:u16)');s=rep(s,'if p<1024||p==target','if p<1024||p==target||p==other||target>=other');s=rep(s,'target=${target} PID','targets=${target},${other} PID');s=rep(s,'seed_response(k,target)','seed_response(k,target,other)')
 s=rep(s,'if std.sys.Env.arg(1).is_some(){return 3};let .Some(p)=parse_port(s) else{return 3};provide{std.sys.Host}{try{serve(p)?}','let .Some(t)=std.sys.Env.arg(1) else{return 3};if std.sys.Env.arg(2).is_some(){return 3};let .Some(p)=parse_port(s) else{return 3};let .Some(q)=parse_port(t) else{return 3};provide{std.sys.Host}{try{serve(p,q)?}');f.write_text(s)
 # Same verified archive History source and independent native state. Both
 # seed streams remain open until actual crash. Only final stale-epoch B
 # response is altered after deriving exact canonical original body.
 f=root/'smt-live-client/peer_service.blood';s=f.read_text();s=rep(s,'ONDEMAND_CONNECTIONS:u64=5','ONDEMAND_CONNECTIONS:u64=4');a=s.index(' for p in result{');b=s.index('\n}\npriv fn wait_peer',a)
 s=s[:a]+''' for p in result{
  let .Some(e)=kaspa.archive_on_demand.decode(p) else{fail grpc.Status.internal("archive response decode")}
  if e.payload_field==2{h.bodies_sent+=1
   if h.peer_role==1&&h.mode==3&&h.bodies_sent==1{
    let .Some(w)=kaspa.archive_on_demand.encode(2,0,803,e.payload) else{fail grpc.Status.internal("old epoch lab route")};call.send_message(w.clone())?;h.responses.push(w);return
   }
  }
  call.send_message(p.clone())?;h.responses.push(p.clone())
 }'''+s[b:];f.write_text(s)
 text=''.join(f'{sha(f)}  {f.relative_to(root)}\n'for f in sorted(root.rglob('*'))if f.is_file());out=D/'STAGED-SHA256.txt'
 if write:out.write_text(text)
 else:assert out.read_text()==text
 print(len(text.splitlines()),'exact staged sparse crash/restart sources',flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--net',type=Path,required=True);a.add_argument('--smt',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();sources(o.write_pins);[p.mkdir(parents=True)for p in (o.stage,o.net,o.smt)];stage(o.stage,o.net,o.smt,o.write_pins)
