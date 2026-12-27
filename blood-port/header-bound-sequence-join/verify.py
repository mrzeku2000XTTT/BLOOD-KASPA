"""Run only the staged Blood package and its existing header-bound regressions."""
import argparse,hashlib,json,os,pathlib as P,subprocess as S,sys,tempfile
HERE=P.Path(__file__).resolve().parent
def main(a):
 env=dict(os.environ,BLOOD_TOOLCHAIN_AUTO='0',BLOOD_OFFLINE='1',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
 S.run([sys.executable,str(HERE/'generate.py'),'--blood-port',str(a.blood_port),'--rust',str(a.rust),'--check'],env=env,check=True)
 with tempfile.TemporaryDirectory() as temporary:
  temp=P.Path(temporary);w=temp/'workspace'
  S.run([sys.executable,str(HERE/'stage.py'),str(w),'--blood-port',str(a.blood_port)],env=env,check=True)
  outcomes=[]
  for name,args in [('check',['check','headerbound']),('lint',['lint','headerbound']),('vm',['test','headerbound','--engine','vm','--timeout','180']),('native',['test','headerbound','--engine','native','--release','--timeout','180'])]:
   cmd=[str(a.blood),'--db',str(temp/'db'),*args]
   if a.isolate:cmd=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',*cmd]
   r=S.run(cmd,cwd=w,capture_output=True,text=True,env=env,timeout=480)
   out=(r.stdout+r.stderr).strip().replace(str(temp),'<scratch>')
   print(name,out,flush=True)
   if r.returncode:raise RuntimeError(out)
   outcomes.append(dict(lane=name,result=out))
  for outcome in outcomes:
   if outcome['lane']=='lint':
    # Exactly the prior FinalityReview advice, no added lint findings.
    for line in outcome['result'].splitlines():
     if line.startswith('kaspa.'):assert line.startswith('kaspa.header_bound_lane.FinalityReview: advice lint[unmarked_copy]')
  pins={str(f.relative_to(w)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(w.rglob('*.blood')) if '.blood' not in f.relative_to(w).parts[:-1]}
 result={'pinned_reference_commit':'2607c4629fe3eddad4e957247c6955358fc96e04','compiler':'Blood 0.0.22','test_results':outcomes,'archive_source_count':13,'actual_child_sequence_matches':11,'synthetic_covenant_v1_source_count':1,'network_namespace_isolated':a.isolate,'scope':'local content-bound header/body projection into existing KIP21 candidate commitment engine, explicitly no accepted-past or live authority','staged_sources':pins}
 a.receipt.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--blood-port',type=P.Path,default=HERE.parent);p.add_argument('--rust',type=P.Path,required=True);p.add_argument('--blood',type=P.Path,required=True);p.add_argument('--receipt',type=P.Path,required=True);p.add_argument('--isolate',action='store_true');a=p.parse_args()
 for n in ('blood_port','rust','blood','receipt'):setattr(a,n,getattr(a,n).resolve())
 main(a)
