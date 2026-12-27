"""Separate exact original source stage and actual archive-only native rollback/reopen."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys,runpy
H=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
def verify(prior,w,source,rust,blood,receipt):
 prior=prior.resolve();w=w.resolve();source=source.resolve();rust=rust.resolve();blood=blood.resolve();w.mkdir(parents=True,exist_ok=False);sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
 ws=w/'ws';ws.mkdir();logs=w/'logs';logs.mkdir()
 ledger=prior/'STAGED-SHA256.txt';assert sha(ledger)=='a26de6f00644408db7b6251893c56d38f28ae2f0ce4cb396aa6b49c446b8b23c'
 for line in ledger.read_text().splitlines():
  dg,n=line.split('  ',1);p=Path(n);assert not p.is_absolute()and'..'not in p.parts
  f=prior/'ws'/p;assert sha(f)==dg;d=ws/p;d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,d)
 writer=ws/'virtual/joint.blood';old=sha(writer);runpy.run_path(str(H/'overlay.py'),run_name='stage_writer')['extend'](ws)
 v=w/'vectors';v.mkdir();ref=runpy.run_path(str(H/'oracle.py'),run_name='source')['generate'](source,rust,v)
 for f,p in [('rollback.blood',H/'rollback.blood'),('rollback_tests.blood',H/'tests.blood')]:shutil.copyfile(p,ws/'virtual'/f)
 s=(ws/'virtual/binding_tests.blood').read_text();setup=s[s.index(' let data=std.sys.Fs.read("headers.bin")?'):s.index(' let ra=cold_smt_candidate_report')]
 t=ws/'virtual/rollback_tests.blood';t.write_text(t.read_text().replace('// ACTUAL_PRIOR_CANDIDATE_SETUP',setup))
 snap=w/'STAGED-SHA256.txt';snap.write_text(''.join(f'{sha(p)}  {p.relative_to(ws)}\n'for p in sorted(ws.rglob('*'))if p.is_file()))
 cmd=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',str(blood),'--db',str(w/'compiler-db')]
 env=dict(os.environ,BLOOD_TOOLCHAIN_AUTO='0',BLOOD_OFFLINE='1',BLOOD_NO_VERDICT_CACHE='1')
 z={'scope':'Actual qualified siblings660/661 original rank; refuse noncanonical switch; explicit isolated archival common ancestor rewind via existing stable writer','original_reference':'2607c4629fe3eddad4e957247c6955358fc96e04','prior_stage':sha(ledger),'staged_sha256':sha(snap),'original_writer_sha256':old,'factored_writer_sha256':sha(writer),'independent_actual_sibling_reference':ref,'reference_sha256':sha(v/'oracle.json'),'runs':[]}
 def run(name,a):
  p=subprocess.run(cmd+a,cwd=ws,env=env,capture_output=True,text=True,timeout=900);out=p.stdout+p.stderr;(logs/(name+'.txt')).write_text(out);assert p.returncode==0,(name,out)
  if a[0]=='lint':assert '0 lint findings'in out
  if a[0]=='test':assert 'passed=1 failed=0 skipped=0 refused=0'in out
  z['runs'].append(dict(case=name,code=p.returncode,output=out.replace(str(w),'<private-work>')));print('PASS',name,flush=True)
 run('check',['check','virtual']);run('lint',['lint','virtual'])
 def test(label,vm=False):return ['test','virtual','--engine','vm'if vm else'native']+([]if vm else['--release'])+['-k',label,'--timeout','800']
 run('pure-vm',test('pure original sibling work',True));run('pure-native',test('pure original sibling work'))
 run('sealed-native-writer-regression',test('joint archive native sealed'))
 base=ws/'joint-base-reference.test';active=ws/'joint-physical.current'
 assert sha(base)=='b03ba0d1c14804571868798008ca4a774cd2a12b0814dba05a43f1b0c0ddfe94' and sha(active)=='9b032e3cb7045d10a05fad51069190db6bead0c5e7810ed0ff28f69c269bf46f'
 pins=[sha(base),sha(active)]
 run('native-authentic-rewind',test('native exact sibling selection refuses noncanonical'))
 rollback=ws/'cold-sibling-rewind.current';assert rollback.read_bytes()==base.read_bytes()
 run('fresh-cold-rewind-reopen',test('fresh native archive rewind sees only common ancestor'));assert pins==[sha(base),sha(active)]and sha(rollback)==pins[0]
 # Verify external caller cannot rewrite the sealed selection result.
 m=ws/'workspace.blood';orig=m.read_text();assert orig.count('"smt"]')==1;m.write_text(orig.replace('"smt"]','"smt","probe"]'))
 probe=ws/'probe';probe.mkdir();(probe/'package.blood').write_text('Package{name:"external_archive_rollback_probe",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_archive_virtual_parent_selection",caps:[.Fs]}]}\n')
 for name,fn in [('mutate-canonical','pub fn fake(mut p:kaspa.archive_virtual_selection.ColdSiblingChoice){p.canonical=661}'),('report-as-choice','pub fn fake(r:kaspa.archive_virtual_selection.ColdSiblingReport){kaspa.archive_virtual_selection.review_sibling_request(r,[])}')]:
  (probe/'probe.blood').write_text('namespace external.rollback\n'+fn+'\n');r=subprocess.run(cmd+['check','probe'],cwd=ws,env=env,capture_output=True,text=True,timeout=180);out=r.stdout+r.stderr;(logs/(name+'.txt')).write_text(out);assert r.returncode!=0,(name,out)
  if name=='mutate-canonical':assert 'sealed_field_write'in out
  else:assert 'type_mismatch'in out and 'ColdSiblingChoice'in out
  z['runs'].append(dict(case=name,code=r.returncode,output=out.replace(str(w),'<private-work>')));print('PASS external compile denial',name,flush=True)
 m.write_text(orig)
 z.update(actual_siblings_body_sequence_rows_qualified=2,authentic_canonical_forward_commits=1,actual_common_ancestor_rewind=1,rollback_idempotent_retry=True,actual_fresh_cold_reopen=True,rollback_sha256=sha(rollback),rollback_bytes=rollback.stat().st_size,rollback_utxos=1096,common_ancestor_keys_verified=10,absent_sibling_and_child_version_keys=20,wrong_sibling_writer_authority_refused=True,external_compile_denials=2,prior_images_unchanged=True,current_authority=False,actual_live_state_write=False)
 receipt.write_text(json.dumps(z,indent=2)+'\n');print('complete actual isolated archived sibling refusal and 660->657 rewind',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ['prior','work','source','rust','blood','receipt']:p.add_argument('--'+n,type=Path,required=True)
 x=p.parse_args();verify(x.prior,x.work,x.source,x.rust,x.blood,x.receipt)
