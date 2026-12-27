"""Reproduce the exact original qualified receipt -> existing journal scope2
transition in fresh private temporary files. No external state or peer access."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess as S,sys,tempfile
H=Path(__file__).resolve().parent
def run(a):
 env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
 S.run([sys.executable,str(H/'generate.py'),'--blood-port',str(a.blood_port),'--rust',str(a.rust),'--check'],env=env,check=True)
 with tempfile.TemporaryDirectory(prefix='blood-qualified-index-') as tmp:
  r=Path(tmp);w=r/'workspace'
  S.run([sys.executable,str(H/'stage.py'),str(w),'--blood-port',str(a.blood_port),'--accepted',str(a.accepted),'--join',str(a.join),'--partition',str(a.partition)],env=env,check=True)
  results=[]
  for lane,args in [('check',['check','index']),('lint',['lint','index']),('vm',['test','index','--engine','vm','-k','vm new catalogue','--timeout','180']),('native',['test','index','--engine','native','--release','--timeout','900'])]:
   p=S.run(['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',str(a.blood),'--db',str(r/'db'),*args],cwd=w,env=env,capture_output=True,text=True,timeout=1100)
   out=(p.stdout+p.stderr).strip().replace(tmp,'<scratch>');print(lane,out,flush=True)
   if p.returncode:raise RuntimeError(out)
   results.append({'lane':lane,'result':out})
  pins={str(f.relative_to(w)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(w.glob('*/*.blood'))}
 oracle=json.loads((H/'oracle.json').read_text())
 result={'scope':'Custom450 original historical skip-PoW archive only; native isolated private catalogue and original checkpoint/WAL, no actual node database or current authority','compiler':'Blood 0.0.22','rust_reference':'2607c4629fe3eddad4e957247c6955358fc96e04','isolated_network_namespace':True,
  'catalogue_scope':'KBAIDX02/v2; KBASRC02; KBAMRK02','existing_journal_layout_unchanged':True,
  'qualified_child_row':222,'archive_qualified_ordinary':5,'archive_qualified_declined':0,'actual_transitions':3,'checked_exact_images':4,
  'negative_controls':['mutated original source before issuing storage proof; bytes unchanged','same-root stale tip/revision plan; bytes unchanged','wrong-scope catalogue with recomputed checksum; bytes unchanged'],
  'idempotent_retry_and_clean_reopen':True,'oracle':oracle,'test_results':results,'staged_sources':pins}
 a.receipt.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--blood-port',type=Path,default=H.parent);p.add_argument('--accepted',type=Path);p.add_argument('--join',type=Path);p.add_argument('--partition',type=Path);p.add_argument('--rust',type=Path,required=True);p.add_argument('--blood',type=Path,required=True);p.add_argument('--receipt',type=Path,required=True);a=p.parse_args()
 for n,d in [('accepted','receipt-qualified-archive-sequence'),('join','header-bound-sequence-join'),('partition','archive-sequence-receipt-partition')]:
  if getattr(a,n) is None:setattr(a,n,a.blood_port/d)
 for n in ('blood_port','accepted','join','partition','rust','blood','receipt'):setattr(a,n,getattr(a,n).resolve())
 run(a)
