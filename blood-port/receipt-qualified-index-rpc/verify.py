"""Fresh owner regression and native private protobuf process verifier."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess as S,sys,tempfile
H=Path(__file__).resolve().parent
def run(a):
 env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
 S.run([sys.executable,str(a.prior/'generate.py'),'--blood-port',str(a.blood_port),'--rust',str(a.rust),'--check'],env=env,check=True)
 def stage(w,kind):
  args=[]
  for n in ('blood_port','accepted','join','partition','prior','crash','query'):args.extend(['--'+n.replace('_','-'),str(getattr(a,n))])
  S.run([sys.executable,str(H/'stage.py'),str(w),*args,*(['--owner-only'] if kind=='owner' else ['--writer-only'] if kind=='writer' else [])],env=env,check=True)
 with tempfile.TemporaryDirectory(prefix='blood-qualified-rpc-') as tmp:
  r=Path(tmp);owner=r/'owner';q=r/'rpc';w=r/'writer'
  for p,k in ((owner,'owner'),(q,'rpc'),(w,'writer')):stage(p,k)
  def pins(work):return {str(f.relative_to(work)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(work.glob('*/*.blood'))}
  results=[];iso=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL']
  def command(label,work,db,args):
   p=S.run([*iso,str(a.blood),'--db',str(r/db),*args],cwd=work,env=env,capture_output=True,text=True,timeout=1100)
   out=(p.stdout+p.stderr).strip().replace(tmp,'<scratch>');print(label,out,flush=True)
   if p.returncode:raise RuntimeError(out)
   results.append({'lane':label,'result':out})
  command('owner-check',owner,'owner-db',['check','index'])
  command('owner-lint',owner,'owner-db',['lint','index'])
  command('owner-vm-scope',owner,'owner-db',['test','index','--engine','vm','-k','vm','--timeout','180'])
  command('owner-native-regression',owner,'owner-db',['test','index','--engine','native','--release','--timeout','900'])
  command('rpc-check',q,'rpc-db',['check','index'])
  command('rpc-build',q,'rpc-db',['build','kaspa.archiveindex.main','--release','-o',str(r/'rpc-exe')])
  command('writer-check',w,'writer-db',['check','index'])
  command('writer-build',w,'writer-db',['build','kaspa.archiveindex.main','--release','-o',str(r/'writer-exe')])
  S.run([*iso,sys.executable,str(H/'verify_rpc.py'),'--exe',str(r/'rpc-exe'),'--writer',str(r/'writer-exe'),'--out',str(r/'actual'),
    '--blood-port',str(a.blood_port),'--rust',str(a.rust),'--prior',str(a.prior),'--query',str(a.query),'--outer',os.readlink('/proc/self/ns/net')],env=env,check=True,timeout=1800)
  receipt=json.loads((r/'rpc-receipt.json').read_text())
  receipt.update(compiler='Blood 0.0.22',rust_reference='2607c4629fe3eddad4e957247c6955358fc96e04',test_results=results,
      owner_staged_sources=pins(owner),rpc_staged_sources=pins(q),writer_staged_sources=pins(w),no_writer_in_rpc_entry=True,original_persistent_layout_unchanged=True)
 a.receipt.write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--blood-port',type=Path,default=H.parent)
 for n in ('accepted','join','partition','prior','crash','query'):p.add_argument('--'+n,type=Path)
 for n in ('rust','blood','receipt'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args()
 for n,d in [('accepted','receipt-qualified-archive-sequence'),('join','header-bound-sequence-join'),('partition','archive-sequence-receipt-partition'),('prior','receipt-qualified-persistent-index'),('crash','receipt-qualified-index-crash'),('query','receipt-qualified-index-query')]:
  if getattr(a,n) is None:setattr(a,n,a.blood_port/d)
 for n in ('blood_port','accepted','join','partition','prior','crash','query','rust','blood','receipt'):setattr(a,n,getattr(a,n).resolve())
 run(a)
