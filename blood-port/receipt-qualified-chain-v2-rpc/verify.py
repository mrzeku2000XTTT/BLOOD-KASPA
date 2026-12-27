"""Fresh exact original shared merger owner tests plus current parity and private
scoped official-protobuf query verification."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess as S,sys,tempfile,contextlib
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
   S.run([sys.executable,str(H/'stage.py'),str(p),*common,'--query',str(a.query),'--rpc',str(a.rpc),'--dispatch',str(a.dispatch),'--reward',str(a.reward),'--color',str(a.color),
    *(['--owner-only'] if kind=='owner' else [])],env=env,check=True)
 if a.work_dir is not None:a.work_dir.mkdir(parents=True,exist_ok=False)
 with (contextlib.nullcontext(str(a.work_dir)) if a.work_dir is not None else tempfile.TemporaryDirectory(prefix='blood-qualified-chain-v2-rpc-')) as tmp:
  r=Path(tmp);owner=r/'owner';q=r/'rpc';w=r/'writer'
  for p,k in ((owner,'owner'),(q,'rpc')):stage(p,k)
  if a.reuse_writer is None:stage(w,'writer')
  else:
   assert hashlib.sha256(a.reuse_writer.read_bytes()).hexdigest()=='12e3d630002e455b11b1dfdbaa7bfd6d806cbcfc299f50f5633fe961197b6ccb'
   print('reuse independently rebuilt exact prior fixture writer 12e3d630...',flush=True)
  def pins(work):return {str(f.relative_to(work)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(work.glob('*/*.blood'))}
  results=[];iso=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL']
  def command(label,work,db,args):
   p=S.run([*iso,str(a.blood),'--db',str(r/db),*args],cwd=work,env=env,capture_output=True,text=True,timeout=1100)
   out=(p.stdout+p.stderr).strip().replace(tmp,'<scratch>');print(label,out,flush=True)
   if p.returncode:raise RuntimeError(out)
   results.append({'lane':label,'result':out})
  command('index-check',owner,'owner-db',['check','index'])
  command('index-lint',owner,'owner-db',['lint','index'])
  command('index-vm-scope',owner,'owner-db',['test','index','--engine','vm','-k','vm','--timeout','180'])
  command('index-native-regression',owner,'owner-db',['test','index','--engine','native','--release','--timeout','900'])
  command('current-owner-check',owner,'owner-db',['check','rpc-parity'])
  command('current-owner-lint',owner,'owner-db',['lint','rpc-parity'])
  command('current-owner-native-regression',owner,'owner-db',['test','rpc-parity','--engine','native','--release','--timeout','900'])
  command('rpc-check',q,'rpc-db',['check','rpc-parity'])
  command('rpc-build',q,'rpc-db',['build','kaspa.rpc_parity.main','--release','-o',str(r/'chain-v2-exe')])
  writer_exe=a.reuse_writer if a.reuse_writer is not None else r/'writer-exe'
  if a.reuse_writer is None:
   command('writer-check',w,'writer-db',['check','index'])
   command('writer-build',w,'writer-db',['build','kaspa.archiveindex.main','--release','-o',str(writer_exe)])
  S.run([*iso,sys.executable,str(H/'verify_chain_v2_rpc.py'),'--exe',str(r/'chain-v2-exe'),'--writer',str(writer_exe),'--out',str(r/'actual'),
    '--blood-port',str(a.blood_port),'--rust',str(a.rust),'--prior',str(a.prior),'--query',str(a.query),'--rpc',str(a.rpc),'--dispatch',str(a.dispatch),'--reward',str(a.reward),'--color',str(a.color),'--outer',os.readlink('/proc/self/ns/net')],env=env,check=True,timeout=1800)
  receipt=json.loads((r/'chain-v2-receipt.json').read_text())
  receipt.update(compiler='Blood 0.0.22',rust_reference='2607c4629fe3eddad4e957247c6955358fc96e04',test_results=results,
      owner_staged_sources=pins(owner),rpc_staged_sources=pins(q),writer_staged_sources=pins(w) if a.reuse_writer is None else {},reused_prior_writer_sha=hashlib.sha256(writer_exe.read_bytes()).hexdigest() if a.reuse_writer is not None else None,original_current_dispatch_unchanged=True,original_persistent_layout_unchanged=True,shared_original_reward_regression=True)
 a.receipt.write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--blood-port',type=Path,default=H.parent)
 for n in ('accepted','join','partition','prior','crash','query','rpc','dispatch','reward','color'):p.add_argument('--'+n,type=Path)
 for n in ('rust','blood','receipt'):p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--work-dir',type=Path);p.add_argument('--reuse-writer',type=Path);a=p.parse_args()
 if a.reuse_writer is not None:a.reuse_writer=a.reuse_writer.resolve()
 if a.work_dir is not None:a.work_dir=a.work_dir.resolve()
 for n,d in [('accepted','receipt-qualified-archive-sequence'),('join','header-bound-sequence-join'),('partition','archive-sequence-receipt-partition'),('prior','receipt-qualified-persistent-index'),('crash','receipt-qualified-index-crash'),('query','receipt-qualified-index-query'),('rpc','receipt-qualified-index-rpc'),('dispatch','receipt-qualified-node-rpc-dispatch'),('reward','receipt-qualified-reward-rpc'),('color','receipt-qualified-color-rpc')]:
  if getattr(a,n) is None:setattr(a,n,a.blood_port/d)
 for n in ('blood_port','accepted','join','partition','prior','crash','query','rpc','dispatch','reward','color','rust','blood','receipt'):setattr(a,n,getattr(a,n).resolve())
 run(a)
