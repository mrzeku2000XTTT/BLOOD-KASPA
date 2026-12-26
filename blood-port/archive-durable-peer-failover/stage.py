#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,runpy,shutil,sys
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent;F=P/'archive-peer-failover-source-only';R=P/'archive-dynamic-restart-resume';J=P/'archive-dynamic-candidate-journal';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def rep(s,a,b):
 assert s.count(a)==1,a;return s.replace(a,b)
def sources(write=False):
 fs=[]
 for a,pin in ((F,'36b8cc81704c9c44d475bc1fae97061ed82273de43d07f4afb2b5da4b2a1659d'),(R,'ae11e1cf79fd7f75dc16411c5522ef2c700fc04e5e096cc6863f126cb271fb7c'),(J,'24772198bfae5db88b7293e9dab6b0a625d4f2a7799473a2e13c3608215bc3ae')):
  assert sha(a/'PACKAGE-SHA256.txt')==pin;fs.append(a/'PACKAGE-SHA256.txt')
  for line in (a/'PACKAGE-SHA256.txt').read_text().splitlines():h,n=line.split('  ');p=a/n;assert sha(p)==h,n;fs.append(p)
 text=''.join(f'{sha(p)}  {p.relative_to(U)}\n'for p in sorted(fs));f=D/'SOURCE-SHA256.txt'
 if write:f.write_text(text)
 else:assert f.read_text()==text
 print(len(fs),'exact prior source-only A/B peer failover + durable journal and recorded restart',flush=True)
def stage(root,net,smt,write=False):
 m=runpy.run_path(str(F/'stage.py'),run_name='frozen_source_only_failover');m['sources'](False);m['stage'](root,net,smt,False)
 r=root/'dynamic-receiver'
 for n in ('replay.blood','disk.blood'):shutil.copyfile(J/n,r/n)
 for n in ('retirement.blood','restart_entry.blood','manager_resume.blood','retirement_tests.blood'):shutil.copyfile(D/'app'/n,r/n)
 # Source-only failover stage already contains exact tested distinct-peer
 # handshake, registry and stale-range checks; change only CLI composition.
 f=r/'registry.blood';s=f.read_text();s=s[:s.index('priv fn failover_run(')]+s[s.index('test "bounded exact peer registration'):];f.write_text(s)
 f=r/'discovery_server.blood';s=f.read_text();s=rep(s,'CASES:u64=5','CASES:u64=9');s=rep(s,'if k<4{return wire_addresses([b,a])};if k==4','if k<8{return wire_addresses([b,a])};if k==8');f.write_text(s)
 f=r/'discovery_client.blood';s=f.read_text();s=rep(s,'namespace kaspa.archive_dynamic','namespace kaspa.archive_dynamic\npriv struct DiscoveryEvidence{manager:kaspa.peer_addresses.Manager,raw:Vec<u8>,nonce:u64}');s=s.replace('Result<kaspa.peer_addresses.Manager,kaspa.peer_addresses.Error>','Result<DiscoveryEvidence,kaspa.peer_addresses.Error>')
 s=rep(s,'if extra.is_some(){return .Err(.Terminal)};m','if extra.is_some(){return .Err(.Terminal)};let manager=m?;.Ok(DiscoveryEvidence{manager:manager,raw:response.clone(),nonce:k.nonce})');f.write_text(s)
 s=(R/'receiver/restart.blood').read_text();s=s[:s.index('priv fn seed_run(')]
 s=rep(s,'priv struct SeedDone{generation:CandidateGeneration,nonce:u64}','priv struct SeedDone{generation:CandidateGeneration,nonce:u64,id:Vec<u8>}')
 s=rep(s,'if !fresh_handshake(mut ch,tx,rx,mut c)?{return .Err(.Authority)}','let .Some(id)=failover_handshake(mut ch,tx,rx,mut c)? else{return .Err(.Authority)}')
 s=rep(s,' .Ok(SeedDone{generation:g,nonce:nonce})',' .Ok(SeedDone{generation:g,nonce:nonce,id:id.clone()})');(r/'restart.blood').write_text(s)
 shutil.copyfile(R/'receiver/restart_tests.blood',r/'restart_tests.blood')
 text=''.join(f'{sha(f)}  {f.relative_to(root)}\n'for f in sorted(root.rglob('*'))if f.is_file());out=D/'STAGED-SHA256.txt'
 if write:out.write_text(text)
 else:assert out.read_text()==text
 print(len(text.splitlines()),'exact durable A/B failover staged sources (previous archive server unchanged)',flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--net',type=Path,required=True);a.add_argument('--smt',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();sources(o.write_pins);[p.mkdir(parents=True)for p in (o.stage,o.net,o.smt)];stage(o.stage,o.net,o.smt,o.write_pins)
