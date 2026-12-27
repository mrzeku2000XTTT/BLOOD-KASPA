"""Exact prior staged archive inputs, separate native cold readiness and pure VM verification."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys,runpy,collections
H=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
def verify(prior,w,source,rust,blood,receipt):
 prior=prior.resolve();w=w.resolve();source=source.resolve();rust=rust.resolve();blood=blood.resolve();w.mkdir(parents=True,exist_ok=False);sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
 ws=w/'ws';ws.mkdir();logs=w/'logs';logs.mkdir()
 ledger=prior/'STAGED-SHA256.txt';assert sha(ledger)=='6a8e25aa0a507b719dbe89214281500f163628d0aee10278226aebe921822754'
 for line in ledger.read_text().splitlines():
  dg,n=line.split('  ',1);p=Path(n);assert not p.is_absolute()and'..'not in p.parts
  f=prior/'ws'/p;assert sha(f)==dg;d=ws/p;d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,d)
 ref=rust/'consensus/src/processes/pruning.rs';tr=rust/'consensus/src/processes/traversal_manager.rs'
 assert sha(ref)=='672951c18621b507617b7a5e68bdae2ee0d29962357d092b879236b34886bcf4'and sha(tr)=='f7aa688f5e1dfe13200656849754dfbf05dd4c5fe5502b9f78acf84fe61f21ae'
 v=w/'vectors';v.mkdir();data=runpy.run_path(str(H/'oracle.py'),run_name='source')['generate'](source,v)
 for f,p in [('readiness.blood',H/'readiness.blood'),('readiness_tests.blood',H/'tests.blood'),('readiness_vectors.blood',v/'vectors.blood')]:shutil.copyfile(p,ws/'virtual'/f)
 snap=w/'STAGED-SHA256.txt';snap.write_text(''.join(f'{sha(p)}  {p.relative_to(ws)}\n'for p in sorted(ws.rglob('*'))if p.is_file()))
 cmd=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',str(blood),'--db',str(w/'compiler-db')]
 env=dict(os.environ,BLOOD_TOOLCHAIN_AUTO='0',BLOOD_OFFLINE='1',BLOOD_NO_VERDICT_CACHE='1')
 z={'scope':'Exact archive header-only readiness join; sealed original cold state, rederived actual selected parent, merges and original sample history; no receipt promotion or current authority','original_reference':'2607c4629fe3eddad4e957247c6955358fc96e04','original_pruning_sha256':sha(ref),'original_traversal_sha256':sha(tr),'prior_stage':sha(ledger),'staged_sha256':sha(snap),'runs':[]}
 def run(name,a):
  p=subprocess.run(cmd+a,cwd=ws,env=env,capture_output=True,text=True,timeout=900);out=p.stdout+p.stderr;(logs/(name+'.txt')).write_text(out);assert p.returncode==0,(name,out)
  if a[0]=='lint':assert '0 lint findings'in out
  if a[0]=='test':assert 'passed=1 failed=0 skipped=0 refused=0'in out
  z['runs'].append(dict(case=name,code=p.returncode,output=out.replace(str(w),'<private-work>')));print('PASS',name,flush=True)
 run('check',['check','virtual']);run('lint',['lint','virtual'])
 def test(label,vm=False):return ['test','virtual','--engine','vm'if vm else'native']+([]if vm else['--release'])+['-k',label,'--timeout','800']
 run('pure-vm',test('pure raw archive readiness',True));run('pure-native',test('pure raw archive readiness'));run('sealed-native-writer',test('joint archive native sealed'))
 base=ws/'joint-base-reference.test';active=ws/'joint-physical.current'
 assert sha(base)=='b03ba0d1c14804571868798008ca4a774cd2a12b0814dba05a43f1b0c0ddfe94' and sha(active)=='9b032e3cb7045d10a05fad51069190db6bead0c5e7810ed0ff28f69c269bf46f'
 pins=[sha(base),sha(active)];run('fresh-native-readiness',test('native joint actual selected parent'))
 assert pins==[sha(base),sha(active)]
 # External callers may not mint or change the sealed readiness result.
 m=ws/'workspace.blood';old=m.read_text();assert old.count('"smt"]')==1;m.write_text(old.replace('"smt"]','"smt","probe"]'))
 probe=ws/'probe';probe.mkdir();(probe/'package.blood').write_text('Package{name:"external_joined_readiness_probe",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_archive_virtual_parent_selection",caps:[.Fs]}]}\n')
 for name,code in [('mutate-point','pub fn fake(mut p:kaspa.archive_virtual_selection.JoinedArchiveReadiness){p.point=0}'),('make-report-permit','pub fn fake(r:kaspa.archive_virtual_selection.JoinedReadinessReport){kaspa.archive_virtual_selection.request_joined_archive_write(r)}')]:
  (probe/'probe.blood').write_text('namespace external.joined_readiness\n'+code+'\n')
  q=subprocess.run(cmd+['check','probe'],cwd=ws,env=env,capture_output=True,text=True,timeout=240);out=q.stdout+q.stderr;(logs/(name+'.txt')).write_text(out);assert q.returncode!=0,(name,out)
  if name=='mutate-point':assert 'sealed_field_write'in out,(name,out)
  else:assert 'JoinedArchiveReadiness'in out and 'JoinedReadinessReport'in out,(name,out)
  z['runs'].append(dict(case=name,rc=q.returncode,output=out.replace(str(w),'<private-work>')));print('PASS expected external compile denial',name,flush=True)
 m.write_text(old)
 labels=['ArchivalHeaderPrerequisites','Malformed','StaleActive','CandidateUnavailable','ParentClaimMismatch','MergeClaimMismatch','SelectedParentStateMissing','MergeSourceStateMissing','PointMismatch','PruningHistory','DepthDeferred']
 z.update(actual_cases=len(data),case_counts={labels[k]:v for k,v in collections.Counter(x['expect']for x in data).items()},header_only_successes=[x for x in data if x['expect']==0],external_compile_denials=2,independent_vectors_sha256=sha(v/'vectors.json'),source_images_unchanged=True,candidate_body_authenticated=False,actual_status_written=False,current_authority=False)
 receipt.write_text(json.dumps(z,indent=2)+'\n');print('complete original cold joined readiness checks',z['actual_cases'],flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ['prior','work','source','rust','blood','receipt']:p.add_argument('--'+n,type=Path,required=True)
 x=p.parse_args();verify(x.prior,x.work,x.source,x.rust,x.blood,x.receipt)
