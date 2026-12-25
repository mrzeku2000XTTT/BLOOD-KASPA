"""Integrated dependency/diagnostic-retention source over exact native relay21.
No previous wire code changes, no fixture arrays in production."""
from pathlib import Path
import argparse,hashlib,re,json,shutil,sys
H=Path(__file__).resolve().parent
BASE='fb26092b4aef4a9cd48ec2339a0bae052bd0fcd55ab2a8a686124581b889725e'
SCHED={'scheduler.blood':'f19b73ffe92984b407c9863d94b2ed9237bbf7f78e2a4e7defe027f9722ea4b7','package.blood':'a4f345b0af22eb62892f46b53e127fbc100015b33d7631dbaec97630ca08b019'}
STORAGE={'current.blood':'c2d194274c2449a9310cba2ca8d7a407febb8f530d9031f7c3e5aacb1e5a755d','staging.blood':'2cbc30ffe123da6125262b0faffeba7d7dbd16bf7e5b58f97cea59b9dc119d3e','package.blood':'cc28e82cc9ffeb08ad5ef9666a7141dfda9e5175c3ff7700df4c76ca225e5d58'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ledger(w):return hashlib.sha256(''.join(f'{sha(p)}  {p.relative_to(w)}\n'for p in sorted(w.rglob('*'))if p.is_file()and not any(q.startswith('.')or q=='__pycache__'for q in p.relative_to(w).parts)).encode()).hexdigest()
def replace(p,a,b):
 s=p.read_text();assert s.count(a)==1,(p,a);p.write_text(s.replace(a,b))
def install(ws,scheduler,storage):
 assert ledger(ws)==BASE
 for folder,pins in ((scheduler,SCHED),(storage,STORAGE)):
  for n,pin in pins.items():assert sha(folder/n)==pin,n
 prior={str(f.relative_to(ws)):sha(f)for f in sorted(ws.rglob('*.blood'))}
 a=ws/'relay-dependency';a.mkdir();b=ws/'relay-durable';b.mkdir()
 for n in SCHED:shutil.copyfile(scheduler/n,a/n)
 for n in STORAGE:shutil.copyfile(storage/n,b/n)
 # Pure scheduler source unchanged. Existing relay/status deps explicitly
 # have Fs ceilings only in integrated node, not standalone tests.
 f=a/'package.blood'
 replace(f,'caps:[]','caps:[.Fs]')
 replace(f,'Dep{name:"kaspa_tn10_relay_orphan_progression"}','Dep{name:"kaspa_tn10_relay_orphan_progression",caps:[.Fs]}')
 replace(f,'Dep{name:"kaspa_tn10_local_predecessor_authority"}','Dep{name:"kaspa_tn10_local_predecessor_authority",caps:[.Fs]}')
 ac=ws/'native-acquire';shutil.copyfile(H/'dependency_review.blood',ac/'dependency_review.blood')
 replace(ac/'package.blood','deps:[','deps:[Dep{name:"kaspa_tn10_relay_dependency_scheduler",caps:[.Fs]},Dep{name:"kaspa_tn10_relay_durable_review",caps:[.Fs]},')
 f=ws/'native-node/unified_entry.blood';needle='if cmd==.Some("offline-relay-replay-review"){return kaspa.tn10_native_acquisition.offline_relay_replay_review_command()}'
 replace(f,needle,needle+'\n   if cmd==.Some("offline-relay-dependency-review"){return kaspa.tn10_native_acquisition.offline_relay_dependency_review_command()}')
 replace(f,' offline-relay-replay-review LOOKAHEAD_PIN FRAME_BUNDLE SHA',' offline-relay-replay-review LOOKAHEAD_PIN FRAME_BUNDLE SHA\\n--offline-acquire PREFIX ROSTER SHA offline-relay-dependency-review LOOKAHEAD_PIN BUNDLE SHA [retain|recover PATH --diagnostic-pair-only]')
 w=ws/'workspace.blood';m=re.search(r'members:\s*(\[[^\]]*\])\s*,\s*toolchain:',w.read_text());assert m
 names=json.loads(m[1]);assert not {'relay-dependency','relay-durable'}&set(names);names+=['relay-dependency','relay-durable'];w.write_text('Workspace { members: '+json.dumps(sorted(names))+', toolchain: "0.0.22" }\n')
 changed=[n for n,x in prior.items()if sha(ws/n)!=x]
 assert sorted(changed)==['native-acquire/package.blood','native-node/unified_entry.blood','workspace.blood']
 final=ledger(ws);assert final=='748ad22855cbe0ade804269e96de65c2c4dfbd88f8453fefce13627deed00ef2','Unexpected dependency stage'
 return {'previousLedger':BASE,'newLedger':final,'previousUnchanged':len(prior)-len(changed),'changed':changed,'schedulerPins':SCHED,'storagePins':STORAGE}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('prior',type=Path);p.add_argument('scheduler',type=Path);p.add_argument('storage',type=Path);p.add_argument('out',type=Path);a=p.parse_args();sys.dont_write_bytecode=True
 assert ledger(a.prior)==BASE;shutil.copytree(a.prior,a.out,ignore=shutil.ignore_patterns('.blood','.git','__pycache__','*.pyc'));r=install(a.out,a.scheduler,a.storage);assert ledger(a.prior)==BASE;print(json.dumps(r,indent=2))
