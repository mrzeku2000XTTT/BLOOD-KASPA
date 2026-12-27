"""Regenerate exact original traversal vectors and test against newly written archive state."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys,runpy,collections
H=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
def verify(cold,w,source,rust,blood,receipt):
 cold=cold.resolve();w=w.resolve();source=source.resolve();rust=rust.resolve();blood=blood.resolve();w.mkdir(parents=True,exist_ok=False)
 sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
 ws=w/'ws';ws.mkdir();logs=w/'logs';logs.mkdir()
 ledger=cold/'STAGED-SHA256.txt';assert sha(ledger)=='fcd6ed5ea5f14fdcdf7b670828913bba507d3732f3f1a0d1c5abee4713ca8836'
 for line in ledger.read_text().splitlines():
  dg,n=line.split('  ',1);p=Path(n);assert not p.is_absolute()and'..'not in p.parts
  f=cold/'ws'/p;assert sha(f)==dg;d=ws/p;d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,d)
 root=rust/'consensus/src/processes';ref=root/'traversal_manager.rs';prune=root/'pruning.rs'
 assert 'fn antipast_traversal('in ref.read_text() and 'pub fn is_valid_pruning_point('in prune.read_text()
 v=w/'vectors';v.mkdir();doc=runpy.run_path(str(H/'oracle.py'),run_name='independent_source')['generate'](source,v)
 for f,p in [('traversal.blood',H/'traversal.blood'),('traversal_tests.blood',H/'tests.blood'),('traversal_vectors.blood',v/'vectors.blood')]:shutil.copyfile(p,ws/'virtual'/f)
 snap=w/'STAGED-SHA256.txt';snap.write_text(''.join(f'{sha(p)}  {p.relative_to(ws)}\n'for p in sorted(ws.rglob('*'))if p.is_file()))
 cmd=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',str(blood),'--db',str(w/'compiler-db')]
 env=dict(os.environ,BLOOD_TOOLCHAIN_AUTO='0',BLOOD_OFFLINE='1',BLOOD_NO_VERDICT_CACHE='1')
 z={'source':'Original public Custom450 explicitly skip-PoW; exact canonical archive rows and sealed physical UTXO/SMT image; no current admission','original_reference':'2607c4629fe3eddad4e957247c6955358fc96e04','original_traversal_sha256':sha(ref),'original_pruning_sha256':sha(prune),'prior_stage':sha(ledger),'staged_sha256':sha(snap),'runs':[]}
 def run(name,a):
  p=subprocess.run(cmd+a,cwd=ws,env=env,capture_output=True,text=True,timeout=900);out=p.stdout+p.stderr;(logs/(name+'.txt')).write_text(out);assert p.returncode==0,(name,out)
  if a[0]=='lint':assert '0 lint findings'in out
  if a[0]=='test':assert 'passed=1 failed=0 skipped=0 refused=0'in out
  z['runs'].append(dict(case=name,code=p.returncode,output=out.replace(str(w),'<private-work>')));print('PASS',name,flush=True)
 run('check',['check','virtual']);run('lint',['lint','virtual'])
 def test(label,vm=False):return ['test','virtual','--engine','vm'if vm else'native']+([]if vm else['--release'])+['-k',label,'--timeout','800']
 run('pure-vm',test('original queue traversal',True));run('pure-native',test('original queue traversal'))
 run('sealed-native-writer',test('joint archive native sealed'))
 base=ws/'joint-base-reference.test';active=ws/'joint-physical.current'
 assert sha(base)=='b03ba0d1c14804571868798008ca4a774cd2a12b0814dba05a43f1b0c0ddfe94' and sha(active)=='9b032e3cb7045d10a05fad51069190db6bead0c5e7810ed0ff28f69c269bf46f'
 pins=[sha(base),sha(active)];run('fresh-native-cold-prerequisite',test('actual archive cold graph'))
 assert pins==[sha(base),sha(active)]
 z.update(walk_vectors=len(doc['walks']),exact_budget_vectors=len(doc['walks']),budget_refusals=sum(x['count']>0 for x in doc['walks'])+sum(x['count']>0 for x in doc['candidates']),candidate_vectors=len(doc['candidates']),candidate_gates=dict(collections.Counter(x['gate']for x in doc['candidates'])),actual_pruning_frontier_vectors=[dict(active=x['active'],point=x['point'],anticone=x['anti'],output=len(x['ordered']),traversal=x['count'],queued=x['queued'])for x in doc['walks']if x['frontier']],ancestry_pair_checks=674**2+677**2,independent_vectors_sha256=sha(v/'vectors.json'),source_images_unchanged=True,current_authority=False,actual_current_status_write=False)
 receipt.write_text(json.dumps(z,indent=2)+'\n');print('complete original cold archive traversal and candidate checks',z['walk_vectors'],z['candidate_vectors'],flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ['cold','work','source','rust','blood','receipt']:p.add_argument('--'+n,type=Path,required=True)
 x=p.parse_args();verify(x.cold,x.work,x.source,x.rust,x.blood,x.receipt)
