"""Fresh owner regression and real persistent private kernel pipe tests."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess as S,sys,tempfile
H=Path(__file__).resolve().parent
def run(a):
 env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
 S.run([sys.executable,str(a.prior/'generate.py'),'--blood-port',str(a.blood_port),'--rust',str(a.rust),'--check'],env=env,check=True)
 common=[]
 for n in ('blood_port','accepted','join','partition','prior','crash'):common.extend(['--'+n.replace('_','-'),str(getattr(a,n))])
 def stage(p,kind):
  if kind=='writer':
   S.run([sys.executable,str(a.query/'stage.py'),str(p),*common,'--writer-only'],env=env,check=True)
  else:
   S.run([sys.executable,str(H/'stage.py'),str(p),*common,'--query',str(a.query),'--rpc',str(a.rpc),'--dispatch',str(a.dispatch),*(['--owner-only'] if kind=='owner' else [])],env=env,check=True)
 with tempfile.TemporaryDirectory(prefix='blood-qualified-rpc-pipe-') as tmp:
  r=Path(tmp);owner=r/'owner';q=r/'pipe';w=r/'writer'
  for p,k in ((owner,'owner'),(q,'pipe'),(w,'writer')):stage(p,k)
  def pins(work):return {str(f.relative_to(work)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(work.glob('*/*.blood'))}
  results=[];iso=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL']
  def command(label,work,db,args):
   p=S.run([*iso,str(a.blood),'--db',str(r/db),*args],cwd=work,env=env,capture_output=True,text=True,timeout=1100)
   out=(p.stdout+p.stderr).strip().replace(tmp,'<scratch>');print(label,out,flush=True)
   if p.returncode:raise RuntimeError(out)
   results.append({'lane':label,'result':out})
  command('owner-check',owner,'owner-db',['check','rpc-parity'])
  command('owner-lint',owner,'owner-db',['lint','rpc-parity'])
  command('owner-vm-scope',owner,'owner-db',['test','rpc-parity','--engine','vm','-k','vm','--timeout','180'])
  command('owner-native-regression',owner,'owner-db',['test','rpc-parity','--engine','native','--release','--timeout','900'])
  command('pipe-check',q,'pipe-db',['check','rpc-parity'])
  command('pipe-build',q,'pipe-db',['build','kaspa.rpc_parity.main','--release','-o',str(r/'pipe-exe')])
  command('writer-check',w,'writer-db',['check','index'])
  command('writer-build',w,'writer-db',['build','kaspa.archiveindex.main','--release','-o',str(r/'writer-exe')])
  S.run([*iso,sys.executable,str(H/'verify_pipe.py'),'--exe',str(r/'pipe-exe'),'--writer',str(r/'writer-exe'),'--out',str(r/'actual'),
    '--blood-port',str(a.blood_port),'--rust',str(a.rust),'--prior',str(a.prior),'--query',str(a.query),'--rpc',str(a.rpc),'--dispatch',str(a.dispatch),'--outer',os.readlink('/proc/self/ns/net')],env=env,check=True,timeout=1800)
  receipt=json.loads((r/'pipe-receipt.json').read_text())
  receipt.update(compiler='Blood 0.0.22',rust_reference='2607c4629fe3eddad4e957247c6955358fc96e04',test_results=results,
      owner_staged_sources=pins(owner),pipe_staged_sources=pins(q),writer_staged_sources=pins(w),no_writer_in_pipe_entry=True,original_scoped_dispatch_unchanged=True,original_persistent_layout_unchanged=True)
 a.receipt.write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--blood-port',type=Path,default=H.parent)
 for n in ('accepted','join','partition','prior','crash','query','rpc','dispatch'):p.add_argument('--'+n,type=Path)
 for n in ('rust','blood','receipt'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args()
 for n,d in [('accepted','receipt-qualified-archive-sequence'),('join','header-bound-sequence-join'),('partition','archive-sequence-receipt-partition'),('prior','receipt-qualified-persistent-index'),('crash','receipt-qualified-index-crash'),('query','receipt-qualified-index-query'),('rpc','receipt-qualified-index-rpc'),('dispatch','receipt-qualified-node-rpc-dispatch')]:
  if getattr(a,n) is None:setattr(a,n,a.blood_port/d)
 for n in ('blood_port','accepted','join','partition','prior','crash','query','rpc','dispatch','rust','blood','receipt'):setattr(a,n,getattr(a,n).resolve())
 run(a)
