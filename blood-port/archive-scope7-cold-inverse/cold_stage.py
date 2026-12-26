#!/usr/bin/env python3
"""Separate exact cold workspace: remove native live network entries/issuers.
Cold root reaches only Env/Fs/Stdio/Process, no transport dependency."""
from pathlib import Path
import argparse,hashlib,runpy,sys
D=Path(__file__).resolve().parent;sys.dont_write_bytecode=True
def stage(root,net,smt,write=False):
 m=runpy.run_path(str(D/'stage.py'),run_name='live_recording_stage');m['sources'](False);m['stage'](root,net,smt,False);r=root/'dynamic-receiver'
 # Preserve only pure helper definitions from former native network entry.
 f=r/'entry.blood';s=f.read_text();pure=s[:s.index('priv fn recv(')]
 for n in ('Negotiated','Score'):
  start=s.index('priv struct '+n+'{');pure+=s[start:s.index('\n',start)+1]
 s=(r/'sparse_client.blood').read_text();i=s.index('priv fn digest_arg(');pure+=s[i:s.index('\n',i)+1];f.write_text(pure)
 for n in ('client.blood','discovery_client.blood','discovery_server.blood','discovery_wire.blood','reconnect.blood','registry.blood','record_fresh.blood','sparse_client.blood','handoff.blood','schedule_tests.blood','sparse_tests.blood','cache_tests.blood'):(r/n).unlink()
 # Remove prior actual-live receipt issuers entirely, while retaining the
 # pure graph and canonical replay needed to derive cold material.
 for n,cut in [('graph.blood','pub struct Acquired'),('cache.blood','priv fn finish_transient('),('scheduler.blood','// A distinct opaque all-live'),('mixed.blood','pub struct SparseMixedEvidence'),('receipt.blood','priv fn verify_mixed_source('),('sparse_record.blood','priv fn sparse_commit('),('cold_record.blood','priv fn cold_commit('),('joint_route.blood','priv fn joint_after(')]:
  f=r/n;s=f.read_text();f.write_text(s[:s.index(cut)])
 f=r/'cold_entry.blood';s=f.read_text();f.write_text(s+'\npub fn main()->u8{provide{std.sys.Host}{cold_main()}}\n')
 f=r/'package.blood';s=f.read_text();old='caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio,.Env],deps:[Dep{name:"grpc",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler]},Dep{name:"http",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler]},';assert s.count(old)==1;s=s.replace(old,'caps:[.Fs,.Process,.Stdio,.Env],deps:[');f.write_text(s)
 # Other staged packages remain exact dependencies, but cold root package has
 # no grpc/http dependency or live-source entry. No cold package Net calls.
 for f in r.glob('*.blood'):
  s=f.read_text();assert 'grpc.Channel'not in s and 'std.sys.Net'not in s,(f.name,'network service')
 text=''.join(f'{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(root)}\n'for f in sorted(root.rglob('*'))if f.is_file());out=D/'COLD-STAGED-SHA256.txt'
 if write:out.write_text(text)
 else:assert out.read_text()==text
 print(len(text.splitlines()),'exact separate cold workspace with no transport dependency or live issuer',flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--net',type=Path,required=True);a.add_argument('--smt',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();[p.mkdir(parents=True)for p in(o.stage,o.net,o.smt)];stage(o.stage,o.net,o.smt,o.write_pins)
