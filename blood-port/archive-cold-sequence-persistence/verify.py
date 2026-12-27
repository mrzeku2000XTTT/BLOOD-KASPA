from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys,runpy
H=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
def verify(prior,w,source,blood,receipt):
 prior=prior.resolve();w=w.resolve();source=source.resolve();blood=blood.resolve();w.mkdir(parents=True,exist_ok=False);sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
 ws=w/'ws';ws.mkdir();logs=w/'logs';logs.mkdir()
 ledger=prior/'STAGED-SHA256.txt';assert sha(ledger)=='4c81348d7ec9e64e646adeadeaf1233e2506067c220d8d3f023696058e226c15'
 for line in ledger.read_text().splitlines():
  dg,n=line.split('  ',1);p=Path(n);assert not p.is_absolute()and'..'not in p.parts
  f=prior/'ws'/p;assert sha(f)==dg;d=ws/p;d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,d)
 seq=ws/'virtual/sequence.blood';pre=sha(seq);runpy.run_path(str(H/'overlay.py'),run_name='stage_receipt')['extend'](ws)
 v=w/'vectors';v.mkdir();records=runpy.run_path(str(H/'oracle.py'),run_name='source')['generate'](source,v)
 for f,p in [('binding.blood',H/'binding.blood'),('binding_tests.blood',H/'tests.blood'),('binding_pins.blood',v/'pins.blood')]:shutil.copyfile(p,ws/'virtual'/f)
 # Use the prior exact verified native setup (no forged qualification or
 # alternate writer). Only extract its already checked source prefix.
 s=(ws/'virtual/sequence_tests.blood').read_text();setup=s[s.index(' let data=std.sys.Fs.read("headers.bin")?'):s.index(' let .Ok(a)=cold_block_sequence_preflight')]
 t=ws/'virtual/binding_tests.blood';t.write_text(t.read_text().replace('// ACTUAL_BODY_SEQUENCE_SETUP',setup))
 snap=w/'STAGED-SHA256.txt';snap.write_text(''.join(f'{sha(p)}  {p.relative_to(ws)}\n'for p in sorted(ws.rglob('*'))if p.is_file()))
 cmd=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',str(blood),'--db',str(w/'compiler-db')]
 env=dict(os.environ,BLOOD_TOOLCHAIN_AUTO='0',BLOOD_OFFLINE='1',BLOOD_NO_VERDICT_CACHE='1')
 z={'scope':'Actual body+sequence-derived archive SMT candidate bytes; canonical660 writer reused unchanged; authentic sibling661 reviewed only and refused canonical permit; no current authority','original_reference':'2607c4629fe3eddad4e957247c6955358fc96e04','prior_stage':sha(ledger),'staged_sha256':sha(snap),'source_sequence_sha256':pre,'receipt_branch_stage_sha256':sha(seq),'independent_candidates':records,'runs':[]}
 def run(name,a):
  p=subprocess.run(cmd+a,cwd=ws,env=env,capture_output=True,text=True,timeout=900);out=p.stdout+p.stderr;(logs/(name+'.txt')).write_text(out);assert p.returncode==0,(name,out)
  if a[0]=='lint':assert '0 lint findings'in out
  if a[0]=='test':assert 'passed=1 failed=0 skipped=0 refused=0'in out
  z['runs'].append(dict(case=name,code=p.returncode,output=out.replace(str(w),'<private-work>')));print('PASS',name,flush=True)
 run('check',['check','virtual']);run('lint',['lint','virtual'])
 def test(label,vm=False):return ['test','virtual','--engine','vm'if vm else'native']+([]if vm else['--release'])+['-k',label,'--timeout','800']
 run('pure-vm',test('pure original sibling version keys',True));run('pure-native',test('pure original sibling version keys'))
 run('sealed-native-writer',test('joint archive native sealed'))
 base=ws/'joint-base-reference.test';active=ws/'joint-physical.current'
 assert sha(base)=='b03ba0d1c14804571868798008ca4a774cd2a12b0814dba05a43f1b0c0ddfe94' and sha(active)=='9b032e3cb7045d10a05fad51069190db6bead0c5e7810ed0ff28f69c269bf46f'
 pins=[sha(base),sha(active)];run('native-authentic-bound-writer',test('native cold sequence candidate binding'))
 commit=ws/'cold-bound-commit.current';assert commit.read_bytes()==active.read_bytes()
 run('fresh-cold-writer-reopen',test('fresh cold writer reopen'));assert pins==[sha(base),sha(active)]and sha(commit)==pins[1]
 z.update(actual_verified_candidate_versions=2,actual_independently_matched_physical_rows=20,actual_canonical_archive_commits=1,idempotent_commit_retry=True,actual_fresh_reopen=True,canonical_commit_sha256=sha(commit),canonical_commit_bytes=commit.stat().st_size,synthetic_isolated_path=True,sibling_canonical_writer_refused=True,canonical_absence_of_sibling_keys=10,prior_images_unchanged=True,current_authority=False,active_current_state_write=False)
 receipt.write_text(json.dumps(z,indent=2)+'\n');print('complete exact archival candidate binder and canonical physical reopen',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ['prior','work','source','blood','receipt']:p.add_argument('--'+n,type=Path,required=True)
 x=p.parse_args();verify(x.prior,x.work,x.source,x.blood,x.receipt)
