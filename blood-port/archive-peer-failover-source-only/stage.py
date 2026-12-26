#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,runpy,shutil,sys
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent;A=P/'peer-discovery-reconnect-loopback';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def replace(s,a,b):
 assert s.count(a)==1,a;return s.replace(a,b)
def sources(write=False):
 assert sha(A/'PACKAGE-SHA256.txt')=='5f16d105809c711aa474ae98de8ebdb9703d58363a20a4beffe5da82a6f6bd2c';fs=[A/'PACKAGE-SHA256.txt']
 for line in (A/'PACKAGE-SHA256.txt').read_text().splitlines():h,n=line.split('  ');p=A/n;assert sha(p)==h;fs.append(p)
 fs+=[U/n for n in ('protocol/flows/src/ibd/negotiate.rs','protocol/flows/src/v10/request_ibd_chain_block_locator.rs','protocol/flows/src/v10/blockrelay/flow.rs','components/addressmanager/src/lib.rs','protocol/p2p/proto/messages.proto','protocol/p2p/proto/p2p.proto')]
 text=''.join(f'{sha(p)}  {p.relative_to(U)}\n'for p in sorted(fs));f=D/'SOURCE-SHA256.txt'
 if write:f.write_text(text)
 else:assert f.read_text()==text
 print(len(fs),'exact prior discovery/reconnect and pinned locator/peer references',flush=True)
def stage(root,net,smt,write=False):
 m=runpy.run_path(str(A/'stage.py'),run_name='frozen_discovery_stage');m['sources'](False);m['stage'](root,net,smt,False)
 r=root/'dynamic-receiver'
 for n in ('registry.blood','manager_extension.blood'):shutil.copyfile(D/'app'/n,r/n)
 shutil.copyfile(D/'app/peer_identity.blood',root/'on-demand-wire/peer_identity.blood');shutil.copyfile(D/'app/stale_range.blood',root/'complete/stale_range.blood')
 f=r/'discovery_client.blood';s=f.read_text();s=s[:s.index('priv fn discovery_run(')];f.write_text(s)
 f=r/'reconnect.blood';s=f.read_text();s=s[:s.index('priv fn reconnect_run(')];a=s.index('priv fn fresh_handshake(');b=s.index('priv fn score_fresh(',a);s=s[:a]+s[b:]
 s=replace(s,'l:Local,mut c:Transient)->Attempt needs','l:Local,mut c:Transient,mut registry:Registry,p:u16)->Attempt needs') if s.count('l:Local,mut c:Transient)->Attempt needs')==1 else s.replace('l:Local,mut c:Transient)->Attempt needs','l:Local,mut c:Transient,mut registry:Registry,p:u16)->Attempt needs')
 s=replace(s,' if !fresh_handshake(mut ch,tx,rx,mut c)?{return .Refused(.Terminal)}',''' let .Some(id)=failover_handshake(mut ch,tx,rx,mut c)? else{mark("FAILOVER HANDSHAKE REFUSED port=${p} candidateAuthority=false\\n")?;return .Refused(.Terminal)}
 let nonce=c.challenges[c.challenges.len()-1];let registered=register(mut registry,p,id,nonce)
 if registered is .Err(e){mark("FAILOVER REGISTRY REFUSED port=${p} reason=${registry_label(e)} candidateAuthority=false\\n")?;return .Refused(.Malformed)}
 if !(register(mut registry,p,id,nonce)is .Err(.Busy)){return .Refused(.Terminal)}
 mark("FAILOVER REGISTER port=${p} id=${hex(id)} nonce=${nonce} active=1 duplicateActiveRefused=true\\n")?''')
 s=replace(s,' let .Some(sr)=route(mut c) else{return .Refused(.Bounds)}',''' if c.graph is .Some(old){if n.high!=old.high||n.low!=old.low||n.point!=c.point{mark("FAILOVER RANGE MISMATCH expected=${hex(old.high)} actual=${hex(n.high)}\\n")?;return .Refused(.Graph)}}
 let .Some(sr)=route(mut c) else{return .Refused(.Bounds)}''')
 s=replace(s,'let r=try_fetch(mut ch,tx,rx,l,mut c)?','let r=try_fetch(mut ch,tx,rx,l,mut c,mut registry,p)?');f.write_text(s)
 # Separate discovery seed advertises two actual localhost endpoints, then
 # an explicit lab duplicate-address response. Neither is a proof issuer.
 f=r/'discovery_server.blood';s=f.read_text();s=replace(s,'CASES:u64=13','CASES:u64=5');a=s.index('priv fn seed_response(');b=s.index('\npriv struct Handler',a)
 s=s[:a]+'''priv fn seed_response(k:u64,target:u16,other:u16)->Option<Vec<u8>>{
 let a=Address{timestamp_bits:0,ip:[127,0,0,1],port:target};let b=Address{timestamp_bits:0,ip:[127,0,0,1],port:other}
 if k<4{return wire_addresses([b,a])};if k==4{return wire_addresses([a.clone(),b,a])};.None
}'''+s[b:]
 s=replace(s,'priv fn serve(target:u16)','priv fn serve(target:u16,other:u16)');s=replace(s,'if p<1024||p==target','if p<1024||p==target||p==other||target>=other')
 s=replace(s,'target=${target} PID','targets=${target},${other} PID');s=replace(s,'seed_response(k,target)','seed_response(k,target,other)')
 s=replace(s,'if std.sys.Env.arg(1).is_some(){return 3};let .Some(p)=parse_port(s) else{return 3};provide{std.sys.Host}{try{serve(p)?}','let .Some(t)=std.sys.Env.arg(1) else{return 3};if std.sys.Env.arg(2).is_some(){return 3};let .Some(p)=parse_port(s) else{return 3};let .Some(q)=parse_port(t) else{return 3};provide{std.sys.Host}{try{serve(p,q)?}');f.write_text(s)
 # Exact original verified sender state gate remains intact. Two independent
 # executable roles bind explicit private namespace ports and expose their
 # own lab identities; negative mode B serves a genuine shorter range only.
 f=root/'smt-live-client/client.blood';s=f.read_text()
 s=replace(s,'priv fn run(port:u16,mode:str,files:SourceFiles)','priv fn run(port:u16,mode:str,files:SourceFiles,peer_role:u64)')
 s=replace(s,'serve_on_demand(service)?','serve_on_demand(service,peer_role)?')
 s=replace(s,'std.sys.Env.arg(10).is_some()','std.sys.Env.arg(11).is_some()')
 s=replace(s,'let .Some(v)=port_arg(port) else{return 3}','let .Some(v)=port_arg(port) else{return 3};let .Some(role)=std.sys.Env.arg(10) else{return 3};let peer_role:u64=if role=="--peer-a"{0}else if role=="--peer-b"{1}else{return 3}')
 s=replace(s,'proof_prefix:pp,state_prefix:sp})?','proof_prefix:pp,state_prefix:sp},peer_role)?');f.write_text(s)
 f=root/'smt-live-client/peer_service.blood';s=f.read_text();s=replace(s,'ONDEMAND_CONNECTIONS:u64=8','ONDEMAND_CONNECTIONS:u64=4')
 s=replace(s,'mode:u64=0,challenge:u64=0','mode:u64=0,peer_role:u64=0,challenge:u64=0')
 s=replace(s,'kaspa.archive_on_demand.version(true,h.wall)','kaspa.archive_on_demand.failover_version(h.peer_role,h.mode,h.wall)')
 s=replace(s,'let t=h.session.clone();let r=kaspa.archive_complete.serve_archive_request(h.view,mut t,raw);h.session=move t','''let requested=raw.clone();if h.peer_role==1&&h.mode==3{
  let .Some(m)=kaspa.archive_on_demand.decode(raw) else{fail grpc.Status.invalid_argument("stale range request decode")}
  if m.payload_field==53&&m.payload.len()==0{let .Some(w)=kaspa.archive_complete.stale_locator_request(h.view) else{fail grpc.Status.internal("original stale range")};requested=move w}
 }
 let t=h.session.clone();let r=kaspa.archive_complete.serve_archive_request(h.view,mut t,requested);h.session=move t''')
 a=s.index(' for p in result{');b=s.index('\n}\npriv fn wait_peer',a)
 s=s[:a]+''' for p in result{
  let .Some(e)=kaspa.archive_on_demand.decode(p) else{fail grpc.Status.internal("archive response decode")}
  if e.payload_field==2{h.bodies_sent+=1}
  call.send_message(p.clone())?;h.responses.push(p.clone())
  if e.payload_field==2&&h.peer_role==0&&h.bodies_sent==11{h.interrupted=true;fail grpc.Status.unavailable("isolated failover source interruption")}
 }'''+s[b:]
 s=replace(s,'priv fn serve_on_demand(service:kaspa.archive_complete.ArchivePeerService)','priv fn serve_on_demand(service:kaspa.archive_complete.ArchivePeerService,role:u64)')
 s=replace(s,'std.sys.SocketAddr.localhost(0)','std.sys.SocketAddr.localhost(if role==0{41001}else{41002})')
 s=replace(s,'rows=${r.rows} root=${hex(r.root)}','rows=${r.rows} role=${role} root=${hex(r.root)}')
 s=replace(s,'mode:k,challenge:kaspa.archive_on_demand.CHALLENGE+k+1','mode:k,peer_role:role,challenge:if role==0{594+k}else{694+k}')
 s=replace(s,'if !closed||!r.pong||kaspa.archive_complete.peer_service_still_active(service).is_err(){return 2}','if !closed||(!(role==1&&k==1)&&!r.pong)||kaspa.archive_complete.peer_service_still_active(service).is_err(){return 2}')
 s=replace(s,'pong=true challenge=${kaspa.archive_on_demand.CHALLENGE+k+1}','role=${role} pong=${r.pong} challenge=${if role==0{594+k}else{694+k}}')
 f.write_text(s)
 text=''.join(f'{sha(f)}  {f.relative_to(root)}\n'for f in sorted(root.rglob('*'))if f.is_file());out=D/'STAGED-SHA256.txt'
 if write:out.write_text(text)
 else:assert out.read_text()==text
 print(len(text.splitlines()),'exact independently verified peer failover staged sources',flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--net',type=Path,required=True);a.add_argument('--smt',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();sources(o.write_pins);[p.mkdir(parents=True)for p in (o.stage,o.net,o.smt)];stage(o.stage,o.net,o.smt,o.write_pins)
