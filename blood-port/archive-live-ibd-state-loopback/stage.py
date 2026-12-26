#!/usr/bin/env python3
"""Exact frozen network and full-state stage merge, additive same-package in-memory handoff."""
from pathlib import Path
import hashlib,json,sys,shutil,runpy,argparse,re
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent;sys.dont_write_bytecode=True
NET=P/'archive-complete-ibd-loopback';STATE=P/'archive-single-stream-ibd-state'
sha=lambda b:hashlib.sha256(b).hexdigest()
def sources(write=False):
 for l in (NET/'PACKAGE-SHA256.txt').read_text().splitlines():
  h,n=l.split('  ');assert sha((NET/n).read_bytes())==h,n
 assert sha((STATE/'SOURCE-SHA256.txt').read_bytes())=='af2a9b416b1448d4b8f9f89c59d647a33d92c9ef510990046af874cb0fea0e62'
 for l in (STATE/'SOURCE-SHA256.txt').read_text().splitlines():
  h,n=l.split('  ');assert sha((STATE/n).read_bytes())==h,n
 files=[NET/n for n in ('PACKAGE-SHA256.txt','SOURCE-SHA256.txt','STAGED-SHA256.txt','VERIFICATION.json','ACTUAL-COMPLETE-IBD.json','stage.py','generate.py','verify_live.py','server/server.blood','client/client.blood')]
 files += [STATE/n for n in ('SOURCE-SHA256.txt','STAGED-SHA256.txt','VERIFICATION.json','stage.py','app/front.blood','app/whole.blood')]
 files += [P/'archive-one-stream-checkpoint-recovery/oracle.py',P/'archive-one-stream-checkpoint-recovery/verify_recovery.py',P/'archive-ibd-proof-backed-replay/generate.py',P/'archive-ibd-proof-backed-replay/fixture-manifest.json']
 text=''.join(f'{sha(p.read_bytes())}  {p.relative_to(U)}\n'for p in sorted(set(files)));f=D/'SOURCE-SHA256.txt'
 if write:f.write_text(text)
 else:assert f.read_text()==text,'source pin mismatch'
 print(len(text.splitlines()),'exact joined source pins, prior network/state package manifests verified',flush=True)
def package_map(root):
 out={}
 for p in root.rglob('package.blood'):
  m=re.search(r'name\s*:\s*"([^"]+)"',p.read_text())
  if m:assert m[1] not in out;out[m[1]]=p.parent
 return out
def production(pkg):
 return {p.name:p for p in pkg.glob('*.blood') if p.name!='package.blood' and 'test' not in p.name}
def stage(root,netroot,write=False):
 # Each original independent stage strict verifies frozen ledger first.
 v=runpy.run_path(str(NET/'stage.py'),run_name='live_original_net_stage');v['sources'](False);v['stage'](netroot,False)
 s=runpy.run_path(str(STATE/'stage.py'),run_name='live_original_state_stage');s['stage'](root)
 n=package_map(netroot);b=package_map(root)
 # Compare all shared production sources; duplicates MUST be byte-identical.
 shared=set(n)&set(b)
 assert len(shared)==23,shared
 for k in shared:
  a,c=production(n[k]),production(b[k])
  for f in a.keys()&c.keys():assert a[f].read_bytes()==c[f].read_bytes(),(k,f)
  extra=a.keys()-c.keys()
  assert extra==({'stream.blood'} if k=='kaspa_peer_message_stream' else {'windows.blood'} if k=='kaspa_scalable_pruning_proof_context' else set()),(k,extra)
 # Same codec namespaces in old state package and differently named network
 # package; byte-identical and existing state dependencies already correct.
 a,c=production(n['blood_kaspa_tx_hash_lab']),production(b['kaspa_txcodec'])
 assert a.keys()==c.keys() and all(a[f].read_bytes()==c[f].read_bytes()for f in a), 'txcodec duplicate'
 assert (n['kaspa_scalable_pruning_proof_context']/'windows.blood').read_bytes()==(b['kaspa_archive_context_windows']/'windows.blood').read_bytes()
 # Network envelope ready; streaming helper not referenced by wire/core and
 # original state exact manifest already declares envelope dependency.
 # Add exact runtime tree and only two previously absent wire packages.
 shutil.copytree(netroot/'pkg',root/'pkg')
 shutil.copytree(netroot/'ordinary-common',root/'ordinary-wire')
 shutil.copytree(netroot/'common',root/'live-wire')
 shutil.copytree(D/'client',root/'live-client')
 # New source overlay sits in same exact prior package, so existing private
 # validated installer/Whole/stage API is reused, not made public or duplicated.
 complete=root/'complete';assert sha((complete/'cli.blood').read_bytes())=='d7ca478bcd97ea5b025913bb008ffee5847628144505ebb6d3e23be50b99261a'
 assert sha((complete/'complete.blood').read_bytes())=='23b5e68635ac678698ba6eb9759e6bb0a2f59067b94eefcb7c2977cee96fea0f'
 shutil.copyfile(D/'app/state_handoff.blood',complete/'state_handoff.blood')
 m=complete/'package.blood';old=m.read_text().strip();assert old.endswith(']}')
 m.write_text(old[:-2]+',Dep{name:"kaspa_archive_complete_ibd"}]}\n')
 w=root/'workspace.blood';old=w.read_text();members=json.loads(old.split('members:',1)[1].split(',toolchain:',1)[0])
 members+=['pkg/grpc','pkg/http','pkg/proto','pkg/schedule','pkg/tls','pkg/tls/io','pkg/verify','ordinary-wire','live-wire','live-client']
 w.write_text('Workspace {members:'+json.dumps(members)+',toolchain:"0.0.22"}\n')
 text=''.join(f'{sha(p.read_bytes())}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file());f=D/'STAGED-SHA256.txt'
 if write:f.write_text(text)
 else:assert f.read_text()==text,'merged stage mismatch'
 print(len(text.splitlines()),'exact merged staged files, 23 shared production packages compared',flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--network-stage',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();sources(o.write_pins);o.stage.mkdir();o.network_stage.mkdir();stage(o.stage,o.network_stage,o.write_pins)
