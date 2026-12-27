"""Fresh source-only repro; owner-only compile checks and actual native lab.
No shared runtime, external peer, credentials, or current chain state."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess as S,sys,tempfile
H=Path(__file__).resolve().parent
def run(a):
 env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
 S.run([sys.executable,str(a.prior/'generate.py'),'--blood-port',str(a.blood_port),'--rust',str(a.rust),'--check'],env=env,check=True)
 def stage(w,lab):
  S.run([sys.executable,str(H/'stage.py'),str(w),'--blood-port',str(a.blood_port),'--accepted',str(a.accepted),'--join',str(a.join),'--partition',str(a.partition),'--prior',str(a.prior),*([] if lab else ['--owner-only'])],env=env,check=True)
 with tempfile.TemporaryDirectory(prefix='blood-qualified-crash-') as tmp:
  r=Path(tmp);owner=r/'owner';w=r/'lab';stage(owner,False);stage(w,True)
  def pins(work):return {str(f.relative_to(work)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(work.glob('*/*.blood'))}
  results=[]
  iso=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL']
  def command(label,work,db,args):
   p=S.run([*iso,str(a.blood),'--db',str(r/db),*args],cwd=work,env=env,capture_output=True,text=True,timeout=1100)
   out=(p.stdout+p.stderr).strip().replace(tmp,'<scratch>');print(label,out,flush=True)
   if p.returncode:raise RuntimeError(out)
   results.append({'lane':label,'result':out})
  command('owner-check',owner,'owner-db',['check','index'])
  command('owner-lint',owner,'owner-db',['lint','index'])
  command('owner-vm-scope',owner,'owner-db',['test','index','--engine','vm','-k','vm new catalogue','--timeout','180'])
  command('owner-native-regression',owner,'owner-db',['test','index','--engine','native','--release','--timeout','900'])
  command('lab-check',w,'lab-db',['check','index'])
  command('lab-build',w,'lab-db',['build','kaspa.archiveindex.main','--release','-o',str(r/'crash-lab')])
  S.run([*iso,sys.executable,str(H/'crash.py'),'--exe',str(r/'crash-lab'),'--out',str(r/'actual'),'--oracle',str(a.prior/'oracle.json'),'--outer',os.readlink('/proc/self/ns/net')],env=env,check=True,timeout=1800)
  receipt=json.loads((r/'crash-receipt.json').read_text())
  receipt.update(compiler='Blood 0.0.22',rust_reference='2607c4629fe3eddad4e957247c6955358fc96e04',test_results=results,
      owner_staged_sources=pins(owner),lab_staged_sources=pins(w),lab_only_fault_hooks=True,original_wal_codec_unchanged=True)
 # Stable source and exact postconditions; actual PIDs/elapsed vary.
 a.receipt.write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--blood-port',type=Path,default=H.parent);p.add_argument('--accepted',type=Path);p.add_argument('--join',type=Path);p.add_argument('--partition',type=Path);p.add_argument('--prior',type=Path);p.add_argument('--rust',type=Path,required=True);p.add_argument('--blood',type=Path,required=True);p.add_argument('--receipt',type=Path,required=True);a=p.parse_args()
 for n,d in [('accepted','receipt-qualified-archive-sequence'),('join','header-bound-sequence-join'),('partition','archive-sequence-receipt-partition'),('prior','receipt-qualified-persistent-index')]:
  if getattr(a,n) is None:setattr(a,n,a.blood_port/d)
 for n in ('blood_port','accepted','join','partition','prior','rust','blood','receipt'):setattr(a,n,getattr(a,n).resolve())
 run(a)
