"""Source-only tx relay integration; exact pinned prior, no fixture code."""
from pathlib import Path
import hashlib,json,re,shutil,sys,argparse
H=Path(__file__).resolve().parent
BASE='748ad22855cbe0ade804269e96de65c2c4dfbd88f8453fefce13627deed00ef2'
PINS=[
 ('tx-relay-capture','acquire/next-tn10-tx-relay-progression',{'txrelay.blood':'1bb6d744bfcec3b456e5c237bec6d978d3165d72c3faf57ebc0e754302ada7b5','package.blood':'a1f4763896565189e5997d428090f49d3a9046dc809bc853d06f9cb96cbeb7ed'}),
 ('tx-request-life','acquire/next-tn10-tx-relay-request-lifecycle',{'lifecycle.blood':'6a31788ae92372d89c79f7d4322289c099c2cd6f52a88936610fe6bb6e3a7c02','package.blood':'dc3b17f7a41d1172163ece710f2316bc0243148d09ec73c7b13d55daa84e68f9'}),
 ('tx-relay-durable','storage/next-tn10-tx-relay-durable-review',{'current.blood':'61abe88b835d493e88e1d348b54cb23e51db79ef0bd75fa8b665864082606726','staging.blood':'1a1ad0b1d099892f925a6a999873a4f7fac5f5e9bb3980fb333aab75292077e6','package.blood':'3aec4492b19077a9f1d53241afd631c750a4f5e6492e5d792e4f661cedddc165'})]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ledger(w):return hashlib.sha256(''.join(f'{sha(p)}  {p.relative_to(w)}\n'for p in sorted(w.rglob('*'))if p.is_file()and not any(q.startswith('.')or q=='__pycache__'for q in p.relative_to(w).parts)).encode()).hexdigest()
def rep(p,a,b):
 s=p.read_text();assert s.count(a)==1,(p,a);p.write_text(s.replace(a,b))
def install(ws,root):
 assert ledger(ws)==BASE
 prev={str(f.relative_to(ws)):sha(f)for f in sorted(ws.rglob('*.blood'))}
 for name,d,pins in PINS:
  src=root/d;dst=ws/name;dst.mkdir()
  for n,pin in pins.items():assert sha(src/n)==pin,n;shutil.copyfile(src/n,dst/n)
  if name!='tx-relay-durable':
   f=dst/'package.blood';rep(f,'caps:[]','caps:[.Fs]');rep(f,'Dep{name:"kaspa_tn10_local_predecessor_authority"}','Dep{name:"kaspa_tn10_local_predecessor_authority",caps:[.Fs]}')
   if name=='tx-request-life':rep(f,'Dep{name:"kaspa_tn10_tx_relay_progression"}','Dep{name:"kaspa_tn10_tx_relay_progression",caps:[.Fs]}')
 ac=ws/'native-acquire';pr=ws/'proof-client'
 for fn in ('tx_progression.blood','offline_tx_review.blood'):shutil.copyfile(H/fn,ac/fn)
 shutil.copyfile(H/'tx_reference.blood',pr/'tx_reference.blood')
 deps='Dep{name:"kaspa_tn10_tx_relay_progression",caps:[.Fs]},Dep{name:"kaspa_tn10_tx_relay_request_lifecycle",caps:[.Fs]},'
 rep(ac/'package.blood','deps:[','deps:['+deps+'Dep{name:"kaspa_tn10_tx_relay_durable_review",caps:[.Fs]},')
 rep(pr/'package.blood','deps:[','deps:['+deps)
 f=ws/'native-node/unified_entry.blood';needle='if cmd==.Some("offline-relay-dependency-review"){return kaspa.tn10_native_acquisition.offline_relay_dependency_review_command()}'
 rep(f,needle,needle+'\n   if cmd==.Some("offline-tx-relay-review"){return kaspa.tn10_native_acquisition.offline_tx_relay_review_command()}\n   if cmd==.Some("loopback-tx-notfound-diagnostic"){return kaspa.tn10_native_acquisition.loopback_tx_notfound_diagnostic_command()}')
 rep(f,' offline-relay-dependency-review LOOKAHEAD_PIN BUNDLE SHA [retain|recover PATH --diagnostic-pair-only]',' offline-relay-dependency-review LOOKAHEAD_PIN BUNDLE SHA [retain|recover PATH --diagnostic-pair-only]\\n--offline-acquire PREFIX ROSTER SHA offline-tx-relay-review LOOKAHEAD_PIN OWNER BUNDLE SHA [retain|recover PATH --diagnostic-pair-only]\\n--offline-acquire PREFIX ROSTER SHA loopback-tx-notfound-diagnostic LOOKAHEAD_PIN PORT --genesis-diagnostic-only')
 w=ws/'workspace.blood';m=re.search(r'members:\s*(\[[^\]]*\])\s*,\s*toolchain:',w.read_text());names=json.loads(m[1]);names += [p[0]for p in PINS];w.write_text('Workspace { members: '+json.dumps(sorted(names))+', toolchain: "0.0.22" }\n')
 changed=sorted(n for n,x in prev.items()if sha(ws/n)!=x);assert changed==['native-acquire/package.blood','native-node/unified_entry.blood','proof-client/package.blood','workspace.blood']
 return {'previousLedger':BASE,'newLedger':ledger(ws),'previousUnchanged':len(prev)-len(changed),'changed':changed,'componentPins':PINS}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('prior',type=Path);p.add_argument('root',type=Path);p.add_argument('out',type=Path);a=p.parse_args();sys.dont_write_bytecode=True
 assert ledger(a.prior)==BASE;shutil.copytree(a.prior,a.out,ignore=shutil.ignore_patterns('.blood','.git','__pycache__','*.pyc'));r=install(a.out,a.root);assert ledger(a.prior)==BASE;print(json.dumps(r,indent=2))
