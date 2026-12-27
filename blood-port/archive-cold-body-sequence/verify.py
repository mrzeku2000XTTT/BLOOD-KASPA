"""Exact prior body-preflight source stage, independent original activity hash oracle, actual native sequence checks."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys,runpy
H=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
def verify(prior,w,source,blood,receipt):
 prior=prior.resolve();w=w.resolve();source=source.resolve();blood=blood.resolve();w.mkdir(parents=True,exist_ok=False);sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
 ws=w/'ws';ws.mkdir();logs=w/'logs';logs.mkdir()
 ledger=prior/'STAGED-SHA256.txt';assert sha(ledger)=='eb3db4ab8ca946025b68eebd4402d09d32f0b6b47464b9a8a1c3e07f52a4c8ed'
 for line in ledger.read_text().splitlines():
  dg,n=line.split('  ',1);p=Path(n);assert not p.is_absolute()and'..'not in p.parts
  f=prior/'ws'/p;assert sha(f)==dg;d=ws/p;d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,d)
 original=ws/'virtual/preflight.blood';pre=sha(original)
 runpy.run_path(str(H/'overlay.py'),run_name='stage_receipt')['extend'](ws)
 v=w/'vectors';v.mkdir();doc=runpy.run_path(str(H/'oracle.py'),run_name='source')['generate'](source,v)
 for f,p in [('sequence.blood',H/'sequence.blood'),('sequence_tests.blood',H/'tests.blood'),('sequence_vectors.blood',v/'vectors.blood')]:shutil.copyfile(p,ws/'virtual'/f)
 snap=w/'STAGED-SHA256.txt';snap.write_text(''.join(f'{sha(p)}  {p.relative_to(ws)}\n'for p in sorted(ws.rglob('*'))if p.is_file()))
 cmd=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',str(blood),'--db',str(w/'compiler-db')]
 env=dict(os.environ,BLOOD_TOOLCHAIN_AUTO='0',BLOOD_OFFLINE='1',BLOOD_NO_VERDICT_CACHE='1')
 z={'scope':'Actual existing native body preflight retained accepted source activity and reauthenticated persisted branch; original KIP21 recomputation both real archival siblings660/661; read-only','original_reference':'2607c4629fe3eddad4e957247c6955358fc96e04','prior_stage':sha(ledger),'staged_sha256':sha(snap),'original_body_preflight_sha256':pre,'receipt_retention_stage_sha256':sha(original),'independent_vectors_sha256':sha(v/'vectors.json'),'runs':[]}
 def run(name,a):
  p=subprocess.run(cmd+a,cwd=ws,env=env,capture_output=True,text=True,timeout=900);out=p.stdout+p.stderr;(logs/(name+'.txt')).write_text(out);assert p.returncode==0,(name,out)
  if a[0]=='lint':assert '0 lint findings'in out
  if a[0]=='test':assert 'passed=1 failed=0 skipped=0 refused=0'in out
  z['runs'].append(dict(case=name,code=p.returncode,output=out.replace(str(w),'<private-work>')));print('PASS',name,flush=True)
 run('check',['check','virtual']);run('lint',['lint','virtual'])
 def test(label,vm=False):return ['test','virtual','--engine','vm'if vm else'native']+([]if vm else['--release'])+['-k',label,'--timeout','800']
 run('pure-vm',test('pure sequence receipt shape',True));run('pure-native',test('pure sequence receipt shape'));run('sealed-native-writer',test('joint archive native sealed'))
 base=ws/'joint-base-reference.test';active=ws/'joint-physical.current'
 assert sha(base)=='b03ba0d1c14804571868798008ca4a774cd2a12b0814dba05a43f1b0c0ddfe94' and sha(active)=='9b032e3cb7045d10a05fad51069190db6bead0c5e7810ed0ff28f69c269bf46f'
 pins=[sha(base),sha(active)]
 run('prior-real-body-preflight-unchanged',test('native cold joined archived preflight'))
 run('fresh-native-body-sequence',test('native real cold sibling body activity sequence commit'))
 assert pins==[sha(base),sha(active)]
 z.update(actual_full_sequence_preflights=2,actual_accepted_activities_per_child=2,actual_distinct_lane_updates_per_child=2,independent_expected=doc,distinct_own_timestamps_same_selected_context=True,sequence_recomputed_here=True,physical_images_unchanged=True,current_authority=False,actual_state_write=False)
 receipt.write_text(json.dumps(z,indent=2)+'\n');print('complete both actual sibling sequence commits',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ['prior','work','source','blood','receipt']:p.add_argument('--'+n,type=Path,required=True)
 x=p.parse_args();verify(x.prior,x.work,x.source,x.blood,x.receipt)
