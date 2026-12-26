#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,runpy,shutil,sys
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent;R=P/'archive-live-dynamic-reconnect';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def replace(s,a,b):
 assert s.count(a)==1,a;return s.replace(a,b)
def sources(write=False):
 assert sha(R/'PACKAGE-SHA256.txt')=='672734d24dd2a93dc71b6888e1f518b5b7ea9c93c4fc0a2f59d135d5ff445186';fs=[R/'PACKAGE-SHA256.txt']
 for line in (R/'PACKAGE-SHA256.txt').read_text().splitlines():h,n=line.split('  ');p=R/n;assert sha(p)==h;fs.append(p)
 fs+=[U/n for n in ('protocol/p2p/proto/messages.proto','protocol/p2p/proto/p2p.proto','protocol/p2p/src/convert/net_address.rs','protocol/p2p/src/convert/messages.rs','protocol/flows/src/v10/address.rs','protocol/flows/src/v10/mod.rs','protocol/flows/src/v11/mod.rs','components/addressmanager/src/lib.rs','components/addressmanager/src/stores/address_store.rs','components/addressmanager/src/stores/mod.rs')]
 text=''.join(f'{sha(p)}  {p.relative_to(U)}\n'for p in sorted(fs));f=D/'SOURCE-SHA256.txt'
 if write:f.write_text(text)
 else:assert f.read_text()==text
 print(len(fs),'exact original Rust flow/codec/address manager and frozen reconnect source pins',flush=True)
def stage(root,net,smt,write=False):
 m=runpy.run_path(str(R/'stage.py'),run_name='frozen_reconnect_stage');m['sources'](False);m['stage'](root,net,smt,False)
 r=root/'dynamic-receiver';f=r/'reconnect.blood';s=f.read_text();s=s[:s.index('pub fn main(')]
 s=replace(s,'priv fn reconnect_run(p:u16,path:str,mode:str)','priv fn reconnect_run(mut manager:kaspa.peer_addresses.Manager,path:str,mode:str)')
 s=replace(s,' for i in 0..MAX_ATTEMPTS{',' for i in 0..MAX_ATTEMPTS{\n  let .Some(p)=kaspa.peer_addresses.choose(mut manager) else{return 2};mark("ADDRESS SELECT attempt=${i+1} port=${p} metadataOnly=true\\n")?')
 s=replace(s,'  if result is .Interrupted{','''  let outcome=if result is .Complete{kaspa.peer_addresses.Outcome.Complete}else if result is .Interrupted{kaspa.peer_addresses.Outcome.Unavailable}else{kaspa.peer_addresses.Outcome.Rejected}
  if !kaspa.peer_addresses.note(mut manager,p,outcome){return 2};let am=kaspa.peer_addresses.report(manager);mark("ADDRESS RESULT attempts=${am.attempts} failures=${am.failures} retired=${am.retired} completed=${am.completed} candidateAuthority=false\\n")?
  if result is .Interrupted{''')
 f.write_text(s)
 for n in ('addresses.blood','discovery_wire.blood','discovery_server.blood','discovery_client.blood','address_tests.blood'):shutil.copyfile(D/'app'/n,r/n)
 text=''.join(f'{sha(f)}  {f.relative_to(root)}\n'for f in sorted(root.rglob('*'))if f.is_file());out=D/'STAGED-SHA256.txt'
 if write:out.write_text(text)
 else:assert out.read_text()==text
 print(len(text.splitlines()),'exact native discovery/client reconnect staged sources',flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--net',type=Path,required=True);a.add_argument('--smt',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();sources(o.write_pins);[p.mkdir(parents=True)for p in (o.stage,o.net,o.smt)];stage(o.stage,o.net,o.smt,o.write_pins)
