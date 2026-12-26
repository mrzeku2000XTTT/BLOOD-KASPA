#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,sys,runpy,shutil
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent;L=P/'archive-live-on-demand-peer';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def replace(s,a,b):assert s.count(a)==1,a;return s.replace(a,b)
def sources(write=False):
 assert sha(L/'PACKAGE-SHA256.txt')=='7c37619dd787563ceff36db4d2bdaecce3be574bd7f0252e6ffd70a18d394258'
 for line in (L/'PACKAGE-SHA256.txt').read_text().splitlines():h,n=line.split('  ');assert sha(L/n)==h,n
 fs=[L/n for n in ('PACKAGE-SHA256.txt','SOURCE-SHA256.txt','STAGED-SHA256.txt','ACTUAL-ON-DEMAND.json','VERIFICATION.json','FIXTURES.json','stage.py','generate.py','verify.py','verify_live.py','app/on_demand.blood','app/peer_service.blood','app/peer_view.blood','common/wire.blood','requester/client.blood')]+[P/'peer-sync-messages/locator.blood',P/'peer-sync-messages/locator_tests.blood',P/'peer-sync-messages/payload.blood',P/'peer-sync-messages/payload_tests.blood',P/'archive-live-smt-ibd-state-loopback/ACTUAL-LIVE-SMT-STATE-IBD.json',P/'archive-live-smt-depth-virtual/VERIFICATION.json',U/'protocol/flows/src/v10/request_block_locator.rs',U/'protocol/flows/src/v10/request_ibd_chain_block_locator.rs',U/'consensus/src/processes/sync/mod.rs',U/'consensus/src/processes/traversal_manager.rs',U/'consensus/src/consensus/mod.rs',U/'protocol/p2p/proto/messages.proto',U/'protocol/p2p/proto/p2p.proto',U/'protocol/p2p/src/convert/messages.rs']
 text=''.join(f'{sha(p)}  {p.relative_to(U)}\n'for p in sorted(fs));f=D/'SOURCE-SHA256.txt'
 if write:f.write_text(text)
 else:assert f.read_text()==text
 print(len(fs),'exact prior on-demand + original Rust locator/schema sources',flush=True)
def stage(root,net,smt,write=False):
 m=runpy.run_path(str(L/'stage.py'),run_name='frozen_on_demand_stage');m['sources'](False);m['stage'](root,net,smt,False)
 for n in ('locator.blood','locator_tests.blood','payload_tests.blood'):shutil.copyfile(P/'peer-sync-messages'/n,root/'on-demand-sync'/n)
 shutil.copyfile(D/'common/locator_wire.blood',root/'on-demand-wire/locator_wire.blood');shutil.copyfile(D/'app/locator.blood',root/'complete/locator.blood')
 f=root/'complete/on_demand.blood';s=f.read_text();s=replace(s,' if s.active{return .Err(.Order)}\n if m.payload_field==45{',' if s.active{return .Err(.Order)}\n if m.payload_field==46||m.payload_field==53{return serve_locator(v,mut s,m)}\n if m.payload_field==45{');f.write_text(s)
 f=root/'smt-live-client/peer_service.blood';s=f.read_text();s=replace(s,'ONDEMAND_CONNECTIONS:u64=7','ONDEMAND_CONNECTIONS:u64=11');f.write_text(s)
 f=root/'on-demand-client/client.blood';s=f.read_text();s=replace(s,'if f!=2&&f!=41&&f!=43{return .None}','if f!=2&&f!=41&&f!=43&&f!=5&&f!=54{return .None}')
 s=replace(s,' if m.payload_field==41{',' if m.payload_field==5||m.payload_field==54{let .Some(h)=kaspa.archive_on_demand.decode_locator(m.payload) else{return false};return h.len()==item.count&&(m.payload_field==54||h.len()>0)}\n if m.payload_field==41{');f.write_text(s)
 text=''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file());out=D/'STAGED-SHA256.txt'
 if write:out.write_text(text)
 else:assert out.read_text()==text
 print(len(text.splitlines()),'exact staged original archive locator sources',flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--net',type=Path,required=True);a.add_argument('--smt',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();sources(o.write_pins);[p.mkdir(parents=True)for p in (o.stage,o.net,o.smt)];stage(o.stage,o.net,o.smt,o.write_pins)
