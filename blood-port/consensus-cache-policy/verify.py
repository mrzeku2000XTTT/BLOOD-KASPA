#!/usr/bin/env python3
"""Small source-only fresh exact original-method differential + VM/native."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys
D=Path(__file__).resolve().parent;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
a=argparse.ArgumentParser();a.add_argument('--blood',type=Path,required=True);a.add_argument('--rustc',type=Path,required=True);a.add_argument('--scratch',type=Path,required=True);a.add_argument('--receipt',type=Path,required=True);o=a.parse_args();s=o.scratch.resolve();s.mkdir();tmp=s/'tmp';tmp.mkdir();stage=s/'stage';stage.mkdir()
os.environ.update(TMPDIR=str(tmp),BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
for line in (D/'SOURCE-SHA256.txt').read_text().splitlines():h,p=line.split('  ');assert sha(D/p)==h,p
cache=stage/'cache';params=stage/'params';cache.mkdir();params.mkdir()
for p in D.glob('*.blood'):shutil.copyfile(p,cache/p.name)
for n in ['package.blood','params.blood','genesis.blood']:shutil.copyfile(D.parent/'consensus-params-activation'/n,params/n)
w='Workspace{members:["cache","params"],toolchain:"0.0.22"}\n';(stage/'workspace.blood').write_text(w)
ledger={str(p.relative_to(stage)):sha(p)for p in sorted(stage.rglob('*.blood'))};assert ledger==json.loads((D/'STAGED-SHA256.json').read_text())
subprocess.run([sys.executable,str(D/'reference.py'),'--work',str(s/'reference'),'--rustc',str(o.rustc.resolve(strict=True))],check=True,timeout=180)
checks=[];blood=str(o.blood.resolve(strict=True))
def step(args,expected=None):
 r=subprocess.run([blood,'--db',str(s/'db'),*args],cwd=stage,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=300);text=r.stdout.replace(str(s),'<scratch>').strip();print(text,flush=True)
 if expected is None:assert r.returncode==0,(args,r.returncode)
 else:assert r.returncode!=0 and expected in text
 checks.append({'args':args,'returncode':r.returncode,'output':text})
step(['check']);step(['lint']);step(['test','--engine','vm','--timeout','100']);step(['test','--engine','native','--timeout','120'])
for x in checks[-2:]:assert 'picked=115 executed=115 passed=115 failed=0 skipped=0 refused=0' in x['output']
p=stage/'probe';p.mkdir();(stage/'workspace.blood').write_text('Workspace{members:["cache","params","probe"],toolchain:"0.0.22"}\n');(p/'package.blood').write_text('Package{name:"probe",src:".",caps:[],deps:[Dep{name:"kaspa_consensus_cache_policy"}]}\n')
for text,err in [('let _b=kaspa.cache_policy.Builder{budget:.None,desired:.None,minimum:0,unit:.None,mode:.Count};0','priv struct literal'),('let b=kaspa.cache_policy.builder();let _x=kaspa.cache_policy.basis(b);0','unbound_name: kaspa.cache_policy.basis')]:
 (p/'probe.blood').write_text('namespace probe.privacy\npub fn forge()->u64{'+text+'}\n');step(['check'],err)
shutil.rmtree(p);(stage/'workspace.blood').write_text(w);step(['check'])
assert ledger=={str(p.relative_to(stage)):sha(p)for p in sorted(stage.rglob('*.blood'))}
r={'compiler':'Blood 0.0.22','reference':'Rusty Kaspa 2.3.0 pinned commit 2607c4629fe3eddad4e957247c6955358fc96e04','source_manifest_sha256':sha(D/'SOURCE-SHA256.txt'),'stage_manifest_sha256':sha(D/'STAGED-SHA256.json'),'reference_receipt_sha256':sha(D/'REFERENCE.json'),'reference_run':json.loads((s/'reference/pins.json').read_text()),'storage_plans':27,'reference_storage_policies':675,'reference_generic_policies':84,'vm_passed':115,'native_passed':115,'privacy_refusals':2,'checks':checks,'actual_cache_allocation':False,'actual_rust_abi_claim':False,'daemon_started':False,'database_written':False,'network_active':False,'live_current_authority':False,'raw_capture_distributed':False,'source_only':True}
o.receipt.write_text(json.dumps(r,indent=2)+'\n')
