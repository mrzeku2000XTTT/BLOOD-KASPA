"""One original row222 acceptance/assembly proof plus exact counterfactual refusal."""
import argparse,hashlib,json,os,pathlib as P,re,subprocess as S,sys,tempfile
H=P.Path(__file__).resolve().parent
def run(a):
 env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
 S.run([sys.executable,str(H/'generate.py'),'--blood-port',str(a.blood_port),'--rust',str(a.rust),'--join',str(a.join),'--check'],check=True,env=env)
 with tempfile.TemporaryDirectory(prefix='blood-actual-source-assembly-') as tmp:
  r=P.Path(tmp);w=r/'workspace'
  S.run([sys.executable,str(H/'stage.py'),str(w),'--blood-port',str(a.blood_port),'--accepted',str(a.accepted),'--join',str(a.join),'--partition',str(a.partition)],check=True,env=env)
  runs=[]
  for lane,args in [('check',['check','integrated']),('lint',['lint','integrated']),('vm',['test','integrated','--engine','vm','-k','vm original row222','--timeout','180']),('native',['test','integrated','--engine','native','--release','--timeout','900'])]:
   p=S.run(['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',str(a.blood),'--db',str(r/'db'),*args],env=env,cwd=w,capture_output=True,text=True,timeout=1100)
   log=(p.stdout+p.stderr).strip().replace(tmp,'<scratch>')
   print(lane,log,flush=True)
   if p.returncode:raise RuntimeError(log)
   runs.append({'lane':lane,'result':log})
  source_pins={str(f.relative_to(w)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(w.glob('*/*.blood'))}
 data=(H/'assembly_vectors.blood').read_text()
 def expected(n):
  m=re.search(r'fn '+n+r'\(\)->Vec<u8>\{\[([^]]+)\]\}',data);return bytes(map(int,m[1].split(','))).hex()
 result={'scope':'exact original Custom450 skip-PoW row222 sealed child acceptance and sequence assembly; counterfactual reduced state never admitted','compiler':'Blood 0.0.22','pinned_reference':'2607c4629fe3eddad4e957247c6955358fc96e04','namespace_isolated':True,
 'archive_actual_declines':0,'archive_known_accepted_evaluations':{'Custom450':14582,'Goref1060':740},'actual_target_row':222,'source_roster':[220,216,217,218,219],
 'original_prestate_utxos':217,'original_successor_utxos':224,'original_fee_sum_sompi':7,'original_ordinary_accepted':5,'original_ordinary_declined':0,'preceding_sequence_arithmetic_checks':220,
 'original_prior_root':expected('original_prior_root'),'original_accepted_state_root':expected('original_child_root'),'original_sequence':expected('original_child_sequence'),'original_payload_root':expected('original_payload_root'),
 'counterfactual_declining_source':216,'counterfactual_expected_sequence':expected('counter_sequence'),'counterfactual_expected_lanes':expected('counter_lanes'),'counterfactual_expected_activity':expected('counter_activity'),'counterfactual_expected_state':expected('counter_state'),
 'test_results':runs,'staged_sources':source_pins}
 a.receipt.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--blood-port',type=P.Path,default=H.parent);p.add_argument('--accepted',type=P.Path);p.add_argument('--join',type=P.Path);p.add_argument('--partition',type=P.Path);p.add_argument('--rust',type=P.Path,required=True);p.add_argument('--blood',type=P.Path,required=True);p.add_argument('--receipt',type=P.Path,required=True);a=p.parse_args()
 for n,d in [('accepted','receipt-qualified-archive-sequence'),('join','header-bound-sequence-join'),('partition','archive-sequence-receipt-partition')]:
  if getattr(a,n) is None:setattr(a,n,a.blood_port/d)
 for n in ('blood_port','accepted','join','partition','rust','blood','receipt'):setattr(a,n,getattr(a,n).resolve())
 run(a)
