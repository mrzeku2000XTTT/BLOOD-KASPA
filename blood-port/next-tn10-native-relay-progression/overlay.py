"""Source-only native relay integration over exact recovered verified20 base.
No protected existing wire functions change or fixture bytes linked."""
from pathlib import Path
import argparse,hashlib,re,json,shutil,sys
H=Path(__file__).resolve().parent
BASE='97af578d62fbfdee9d25f5f131898bacb67fd6edafd9c6a7510d43d78f255b17'
PINS={'relay.blood':'8a324a741fb16fdd2e2d7530ad4e26fdf3abe5d6944c4faac56ee25128fbdbf9','package.blood':'8485de1eaa380a387e75ad7d5b3adb025540d2eb9cf539b32658eb92e127908a'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ledger(w):return hashlib.sha256(''.join(f'{sha(p)}  {p.relative_to(w)}\n'for p in sorted(w.rglob('*'))if p.is_file()and not any(q.startswith('.')or q=='__pycache__'for q in p.relative_to(w).parts)).encode()).hexdigest()
def replace(p,a,b):
 s=p.read_text();assert s.count(a)==1,(p,a);p.write_text(s.replace(a,b))
def install(ws,acquire):
 assert ledger(ws)==BASE
 for n,pin in PINS.items():assert sha(acquire/n)==pin,n
 prior={str(f.relative_to(ws)):sha(f)for f in sorted(ws.rglob('*.blood'))}
 d=ws/'relay-orphan-capture';d.mkdir()
 for n in PINS:shutil.copyfile(acquire/n,d/n)
 # The unified checkpoint/authority packages carry Fs in their ceilings.
 # Original relay code is still entirely pure; grant only dependency ceiling.
 f=d/'package.blood';replace(f,'caps:[]','caps:[.Fs]');replace(f,'Dep{name:"kaspa_tn10_local_predecessor_authority"}','Dep{name:"kaspa_tn10_local_predecessor_authority",caps:[.Fs]}');replace(f,'Dep{name:"kaspa_peer_sync_checkpoint"}','Dep{name:"kaspa_peer_sync_checkpoint",caps:[.Fs]}')
 pc=ws/'proof-client';ac=ws/'native-acquire'
 shutil.copyfile(H/'relay_reference.blood',pc/'relay_reference.blood')
 for n in ('relay_progression.blood','archive_relay_review.blood'):shutil.copyfile(H/n,ac/n)
 replace(pc/'package.blood','deps:[','deps:[Dep{name:"kaspa_tn10_relay_orphan_progression",caps:[.Fs]},Dep{name:"kaspa_tn10_local_predecessor_authority",caps:[.Fs]},')
 replace(ac/'package.blood','deps:[','deps:[Dep{name:"kaspa_tn10_relay_orphan_progression",caps:[.Fs]},')
 f=ws/'native-node/unified_entry.blood';needle='if cmd==.Some("offline-postbody-current-review"){return kaspa.tn10_native_acquisition.offline_postbody_current_review_command()}'
 replace(f,needle,needle+'\n   if cmd==.Some("loopback-relay-diagnostic"){return kaspa.tn10_native_acquisition.loopback_relay_diagnostic_command()}\n   if cmd==.Some("offline-relay-replay-review"){return kaspa.tn10_native_acquisition.offline_relay_replay_review_command()}')
 replace(f,' offline-postbody-current-review LOOKAHEAD_PIN',' offline-postbody-current-review LOOKAHEAD_PIN\\n--offline-acquire PREFIX ROSTER SHA loopback-relay-diagnostic LOOKAHEAD_PIN PORT --genesis-diagnostic-only\\n--offline-acquire PREFIX ROSTER SHA offline-relay-replay-review LOOKAHEAD_PIN FRAME_BUNDLE SHA')
 w=ws/'workspace.blood';t=w.read_text();m=re.search(r'members:\s*(\[[^\]]*\])\s*,\s*toolchain:',t);assert m
 members=json.loads(m[1]);assert 'relay-orphan-capture'not in members;members+=['relay-orphan-capture'];w.write_text('Workspace { members: '+json.dumps(sorted(members))+', toolchain: "0.0.22" }\n')
 changed=[n for n,x in prior.items()if sha(ws/n)!=x]
 assert sorted(changed)==['native-acquire/package.blood','native-node/unified_entry.blood','proof-client/package.blood','workspace.blood']
 final=ledger(ws);assert final=='fb26092b4aef4a9cd48ec2339a0bae052bd0fcd55ab2a8a686124581b889725e','Unexpected combined relay source'
 return {'previousLedger':BASE,'newLedger':final,'unchangedPreviousSourceFiles':len(prior)-len(changed),'changedPreviousSourceFiles':changed,'relayInputPins':PINS}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('prior',type=Path);p.add_argument('acquire',type=Path);p.add_argument('out',type=Path);a=p.parse_args();sys.dont_write_bytecode=True
 assert ledger(a.prior)==BASE;shutil.copytree(a.prior,a.out,ignore=shutil.ignore_patterns('.blood','.git','__pycache__','*.pyc'));r=install(a.out,a.acquire);assert ledger(a.prior)==BASE;print(json.dumps(r,indent=2))
