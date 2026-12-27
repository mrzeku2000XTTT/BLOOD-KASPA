"""Bounded owner tests, not a repeated corpus replay."""
from pathlib import Path as P
import argparse,hashlib,json,os,subprocess as S,sys,tempfile
HERE=P(__file__).resolve().parent
def run(a):
 env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
 S.run([sys.executable,str(HERE/'generate.py'),'--blood-port',str(a.blood_port),'--rust',str(a.rust),'--join-package',str(a.join),'--check'],env=env,check=True)
 with tempfile.TemporaryDirectory(prefix='blood-decline-owner-') as temp:
  root=P(temp);w=root/'workspace'
  S.run([sys.executable,str(HERE/'stage.py'),str(w),'--blood-port',str(a.blood_port),'--prior',str(a.prior),'--join',str(a.join)],env=env,check=True)
  output=[]
  for lane,args in [('check',['check','integrated']),('lint',['lint','integrated']),('vm',['test','integrated','--engine','vm','--timeout','180']),('native',['test','integrated','--engine','native','--release','--timeout','180'])]:
   if lane=='native':
    (w/'integrated/native-mixed.blood').write_bytes((HERE/'native-mixed.blood.native').read_bytes())
   r=S.run(['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',str(a.blood),'--db',str(root/'db'),*args],cwd=w,capture_output=True,text=True,env=env,timeout=360)
   txt=(r.stdout+r.stderr).strip().replace(str(root),'<scratch>')
   print(lane,txt,flush=True)
   if r.returncode:raise RuntimeError(txt)
   output.append(dict(lane=lane,result=txt))
  pins={str(f.relative_to(w)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(w.glob('*/*.blood'))}
 result={'scope':'bounded original body/receipt partition and explicit diagnostic sequence arithmetic only; partial original spent records, no ChildProof or state admission',
  'pinned_upstream':'2607c4629fe3eddad4e957247c6955358fc96e04','original_source_rows':[216,217,218],
  'diagnostic_order':[217,216,218],'selected_coinbase_activities':1,'native_accepted_ordinary_activities':2,'declined_ordinary':1,
  'native_ordinary_fees_sompi':[2,1],'decline_fee_sompi':0,'miner_payload_leaves':3,'native_signature_checks':2,
  'vm_full_mixed_signature_limit':'Initial combined VM case hit the 64 MiB evaluation byte cap; the native-only mixed case retains original checks, VM tests actual decline plus separately scoped typed arithmetic.',
  'compiler':'Blood 0.0.22','isolated_network_namespace':True,'test_results':output,'sources':pins}
 a.receipt.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--blood-port',type=P,default=HERE.parent);p.add_argument('--prior',type=P);p.add_argument('--join',type=P);p.add_argument('--blood',type=P,required=True);p.add_argument('--rust',type=P,required=True);p.add_argument('--receipt',type=P,required=True);a=p.parse_args()
 if a.prior is None:a.prior=a.blood_port/'receipt-qualified-archive-sequence'
 if a.join is None:a.join=a.blood_port/'header-bound-sequence-join'
 for n in ('blood_port','prior','join','blood','rust','receipt'):setattr(a,n,getattr(a,n).resolve())
 run(a)
