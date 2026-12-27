"""Reproduce exact original-archive acceptance/sequence integration.
All Blood calls run inside a fresh Linux user/network namespace; no peers."""
from pathlib import Path as P
import argparse,hashlib,json,os,subprocess as S,sys,tempfile
HERE=P(__file__).resolve().parent
def run(a):
 with tempfile.TemporaryDirectory(prefix='blood-accepted-seq-') as temp:
  root=P(temp);w=root/'workspace'
  env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
  S.run([sys.executable,str(HERE/'stage.py'),str(w),'--blood-port',str(a.blood_port),'--join-package',str(a.join_package),'--prefix',str(a.prefix)],env=env,check=True)
  cmds=[('check',['check','integrated']),('lint',['lint','integrated']),('vm',['test','integrated','--engine','vm','-k','vm original','--timeout','180']),('release',['test','integrated','--engine','native','--release','--timeout','900'])]
  receipts=[]
  for name,args in cmds:
   p=S.run(['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',str(a.blood),'--db',str(root/'db'),*args],cwd=w,env=env,capture_output=True,text=True,timeout=1100)
   txt=(p.stdout+p.stderr).strip().replace(str(root),'<scratch>')
   print(name,txt,flush=True)
   if p.returncode:raise RuntimeError(txt)
   receipts.append({'step':name,'output':txt})
  # All staged sources, including the exact normalized manifests.
  pins={str(f.relative_to(w)):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(w.glob('*/*.blood'))}
  pins['workspace.blood']=hashlib.sha256((w/'workspace.blood').read_bytes()).hexdigest()
 manifest_path=a.blood_port/'archive-ordinary-replay-later/fixture-manifest.json'
 mp=manifest_path.read_bytes()
 assert hashlib.sha256(mp).hexdigest()=='467e0ffe568230e2ac7e070d3253be83a1c35f473a6b4410658e668ccaa3333b'
 m=json.loads(mp)
 selected=[r for r in m['actual'] if 222<=r['row']<=a.prefix]
 assert len(selected)==a.prefix-221 and selected[0]['accepted']==5
 last=selected[-1]
 result={'scope':'CustomArchiveSkipPowOnly; sealed historical source acceptance within the original pinned archive. No current authority, no network, no node-state writes.',
   'pinned_upstream_commit':'2607c4629fe3eddad4e957247c6955358fc96e04','compiler':'Blood 0.0.22',
   'network_namespace_isolated':True,'prefix':a.prefix,'qualified_child_rows':len(selected),
   'qualified_source_appearances':sum(len(x['members']) for x in selected),'accepted_ordinary_occurrences':sum(x['accepted'] for x in selected),'child_own_witnesses':sum(x['own'] for x in selected),'merged_child_rows':sum(len(x['members'])>1 for x in selected),
   'declined_ordinary_occurrences':sum(x['declined'] for x in selected),'last_original_utxos':last['utxo_count'],
   'last_original_utxo_root':last['root'],'last_original_sequence':last['sequence']['sequence'],
   'controls':['archive-only scope/incomplete prefix','exact existing archived receipts through checked child range','same sealed actual row222 receipt with swapped source, tampered header, wrong child refused'],
   'test_results':receipts,'staged_sources':pins}
 a.receipt.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--blood-port',type=P,default=HERE.parent);p.add_argument('--join-package',type=P);p.add_argument('--blood',type=P,required=True);p.add_argument('--receipt',type=P,required=True);p.add_argument('--prefix',type=int,default=320);a=p.parse_args()
 if a.join_package is None:a.join_package=a.blood_port/'header-bound-sequence-join'
 for x in ('blood_port','join_package','blood','receipt'):setattr(a,x,getattr(a,x).resolve())
 run(a)
