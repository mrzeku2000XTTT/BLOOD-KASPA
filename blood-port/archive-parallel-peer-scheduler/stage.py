#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,runpy,shutil,sys
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent;F=P/'archive-peer-failover-source-only';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def rep(s,a,b):assert s.count(a)==1,a;return s.replace(a,b)
def sources(write=False):
 assert sha(F/'PACKAGE-SHA256.txt')=='36b8cc81704c9c44d475bc1fae97061ed82273de43d07f4afb2b5da4b2a1659d';fs=[F/'PACKAGE-SHA256.txt']
 for line in (F/'PACKAGE-SHA256.txt').read_text().splitlines():h,n=line.split('  ');p=F/n;assert sha(p)==h,n;fs.append(p)
 fs+=[U/n for n in ('protocol/flows/src/v10/blockrelay/flow.rs','protocol/p2p/proto/messages.proto','protocol/p2p/proto/p2p.proto')]
 text=''.join(f'{sha(p)}  {p.relative_to(U)}\n'for p in sorted(fs));f=D/'SOURCE-SHA256.txt'
 if write:f.write_text(text)
 else:assert f.read_text()==text
 print(len(fs),'exact source-only prior peer/official protocol refs',flush=True)
def stage(root,net,smt,write=False):
 m=runpy.run_path(str(F/'stage.py'),run_name='source_only_failover');m['sources'](False);m['stage'](root,net,smt,False)
 r=root/'dynamic-receiver'
 # This explicit two-peer scheduler intentionally does not include or use
 # earlier unrelated discovery/address manager exports.
 for n in ('addresses.blood','discovery_wire.blood','discovery_client.blood','discovery_server.blood','address_tests.blood','manager_extension.blood'):(r/n).unlink()
 f=r/'registry.blood';s=f.read_text();s=s[:s.index('priv fn failover_run(')]+s[s.index('test "bounded exact peer registration'):];f.write_text(s)
 for n in ('scheduler.blood','client.blood','schedule_tests.blood'):shutil.copyfile(D/'app'/n,r/n)
 f=root/'smt-live-client/peer_service.blood';s=f.read_text();s=rep(s,'ONDEMAND_CONNECTIONS:u64=4','ONDEMAND_CONNECTIONS:u64=5');s=rep(s,'kaspa.archive_on_demand.failover_version(h.peer_role,h.mode,h.wall)','kaspa.archive_on_demand.failover_version(h.peer_role,0,h.wall)')
 a=s.index('let requested=raw.clone();');b=s.index('h.session=move t',a)+len('h.session=move t');s=s[:a]+'let t=h.session.clone();let r=kaspa.archive_complete.serve_archive_request(h.view,mut t,raw);h.session=move t'+s[b:]
 a=s.index(' for p in result{');b=s.index('\n}\npriv fn wait_peer',a)
 s=s[:a]+''' for p in result{
  let .Some(e)=kaspa.archive_on_demand.decode(p) else{fail grpc.Status.internal("archive response decode")}
  if e.payload_field==2{h.bodies_sent+=1
   // Deliberately malformed wire only after actual sealed History body
   // serialization, never a preloaded or forged canonical source body.
   if h.peer_role==1&&((h.mode==3&&h.bodies_sent==9)||(h.mode==4&&h.bodies_sent==1)){
    let route=if h.mode==3{803u32}else{802u32};let .Some(w)=kaspa.archive_on_demand.encode(2,0,route,e.payload) else{fail grpc.Status.internal("lab route fault")};call.send_message(w.clone())?;h.responses.push(w);return
   }
  }
  call.send_message(p.clone())?;h.responses.push(p.clone())
  if e.payload_field==2&&h.peer_role==1&&h.mode==2&&h.bodies_sent==1{call.send_message(p.clone())?;h.responses.push(p.clone());return}
  if e.payload_field==2&&h.peer_role==0&&h.mode==1&&h.bodies_sent==3{h.interrupted=true;fail grpc.Status.unavailable("isolated source interrupted after three verified body responses")}
 }'''+s[b:]
 s=rep(s,'(!(role==1&&k==1)&&!r.pong)','!r.pong');f.write_text(s)
 text=''.join(f'{sha(f)}  {f.relative_to(root)}\n'for f in sorted(root.rglob('*'))if f.is_file());out=D/'STAGED-SHA256.txt'
 if write:out.write_text(text)
 else:assert out.read_text()==text
 print(len(text.splitlines()),'exact staged two-source scheduler and verified archive server fault-control overlay',flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--net',type=Path,required=True);a.add_argument('--smt',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();sources(o.write_pins);[p.mkdir(parents=True)for p in (o.stage,o.net,o.smt)];stage(o.stage,o.net,o.smt,o.write_pins)
