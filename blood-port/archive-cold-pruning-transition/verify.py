"""Stage the exact previous source ledger and run native + VM in isolated archive scratch."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys,runpy,collections
H=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
def verify(prior,w,source,rust,blood,receipt):
 prior=prior.resolve();w=w.resolve();source=source.resolve();rust=rust.resolve();blood=blood.resolve();w.mkdir(parents=True,exist_ok=False);sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
 ws=w/'ws';ws.mkdir();logs=w/'logs';logs.mkdir()
 ledger=prior/'STAGED-SHA256.txt';assert sha(ledger)=='a4abcebb900d69817088abf522e9d60b1adc6d7b5d03982c5d0e947e4da00186'
 for line in ledger.read_text().splitlines():
  dg,n=line.split('  ',1);p=Path(n);assert not p.is_absolute()and'..'not in p.parts
  f=prior/'ws'/p;assert sha(f)==dg;d=ws/p;d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,d)
 ref=rust/'consensus/src/processes/pruning.rs';assert sha(ref)=='672951c18621b507617b7a5e68bdae2ee0d29962357d092b879236b34886bcf4'
 assert 'pub fn next_pruning_points('in ref.read_text()and'pub fn are_pruning_points_in_valid_chain('in ref.read_text()
 v=w/'vectors';v.mkdir();data=runpy.run_path(str(H/'oracle.py'),run_name='source')['generate'](source,v)
 for f,p in [('transition.blood',H/'transition.blood'),('transition_tests.blood',H/'tests.blood'),('transition_vectors.blood',v/'vectors.blood')]:shutil.copyfile(p,ws/'virtual'/f)
 snap=w/'STAGED-SHA256.txt';snap.write_text(''.join(f'{sha(p)}  {p.relative_to(ws)}\n'for p in sorted(ws.rglob('*'))if p.is_file()))
 cmd=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',str(blood),'--db',str(w/'compiler-db')]
 env=dict(os.environ,BLOOD_TOOLCHAIN_AUTO='0',BLOOD_OFFLINE='1',BLOOD_NO_VERDICT_CACHE='1')
 z={'scope':'Cold original skip-PoW sample-lineage transition and pointed-history diagnostic; old marker explicitly modeled; no current point authority','original_reference':'2607c4629fe3eddad4e957247c6955358fc96e04','original_pruning_sha256':sha(ref),'prior_stage':sha(ledger),'staged_sha256':sha(snap),'runs':[]}
 def run(name,a):
  p=subprocess.run(cmd+a,cwd=ws,env=env,capture_output=True,text=True,timeout=900);out=p.stdout+p.stderr;(logs/(name+'.txt')).write_text(out);assert p.returncode==0,(name,out)
  if a[0]=='lint':assert '0 lint findings'in out
  if a[0]=='test':assert 'passed=1 failed=0 skipped=0 refused=0'in out
  z['runs'].append(dict(case=name,code=p.returncode,output=out.replace(str(w),'<private-work>')));print('PASS',name,flush=True)
 run('check',['check','virtual']);run('lint',['lint','virtual'])
 def test(label,vm=False):return ['test','virtual','--engine','vm'if vm else'native']+([]if vm else['--release'])+['-k',label,'--timeout','800']
 run('pure-vm',test('pure source sample lineage',True));run('pure-native',test('pure source sample lineage'));run('sealed-native-writer',test('joint archive native sealed'))
 base=ws/'joint-base-reference.test';active=ws/'joint-physical.current'
 assert sha(base)=='b03ba0d1c14804571868798008ca4a774cd2a12b0814dba05a43f1b0c0ddfe94' and sha(active)=='9b032e3cb7045d10a05fad51069190db6bead0c5e7810ed0ff28f69c269bf46f'
 pins=[sha(base),sha(active)];run('fresh-native-cold-transition',test('cold original pruning history transition'))
 assert pins==[sha(base),sha(active)]
 labels=['HistoricalAdvance','AlreadyAtSample','DepthDeferred','NotPruningSample','NotSelectedChain','WrongHistory','HistoryOrder','DeferredHistoryProvided','UnknownPoint']
 z.update(actual_archive_cases=len(data),case_counts={labels[k]:v for k,v in collections.Counter(x['expect']for x in data).items()},historical_modeled_transitions=[x for x in data if x['expect']<=2],independent_vectors_sha256=sha(v/'vectors.json'),source_images_unchanged=True,current_authority=False,observed_pruning_marker=False)
 receipt.write_text(json.dumps(z,indent=2)+'\n');print('complete exact cold pruning-transition checks',z['actual_archive_cases'],flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ['prior','work','source','rust','blood','receipt']:p.add_argument('--'+n,type=Path,required=True)
 x=p.parse_args();verify(x.prior,x.work,x.source,x.rust,x.blood,x.receipt)
