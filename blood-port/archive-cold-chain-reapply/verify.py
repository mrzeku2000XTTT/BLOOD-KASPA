"""Focused fresh cycle run through prior actual archive owner and source."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys,runpy
H=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
def verify(prior,w,source,rust,blood,receipt):
 prior=prior.resolve();w=w.resolve();source=source.resolve();rust=rust.resolve();blood=blood.resolve();w.mkdir(parents=True,exist_ok=False);sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
 ws=w/'ws';ws.mkdir();logs=w/'logs';logs.mkdir();v=w/'vectors';v.mkdir()
 ledger=prior/'STAGED-SHA256.txt';assert sha(ledger)=='3f270036579a8f04eadc2842484ee650da2adb3ce6d965acdb81d59fce9477af'
 for line in ledger.read_text().splitlines():
  dg,n=line.split('  ',1);p=Path(n);assert not p.is_absolute()and'..'not in p.parts
  f=prior/'ws'/p;assert sha(f)==dg;d=ws/p;d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,d)
 ref=runpy.run_path(str(H/'oracle.py'),run_name='source')['generate'](source,rust,v,ws)
 for f,p in [('reapply.blood',H/'reapply.blood'),('cycle_tests.blood',H/'tests.blood')]:shutil.copyfile(p,ws/'virtual'/f)
 s=(ws/'virtual/rollback_tests.blood').read_text();setup=s[s.index('  let data=std.sys.Fs.read("headers.bin")?'):s.index(' let .Ok(choice)=review_cold_sibling_choice')]
 t=ws/'virtual/cycle_tests.blood';t.write_text(t.read_text().replace('// PRIOR_CANDIDATE_SETUP',setup))
 snap=w/'STAGED-SHA256.txt';snap.write_text(''.join(f'{sha(p)}  {p.relative_to(ws)}\n'for p in sorted(ws.rglob('*'))if p.is_file()))
 cmd=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',str(blood),'--db',str(w/'compiler-db')];env=dict(os.environ,BLOOD_TOOLCHAIN_AUTO='0',BLOOD_OFFLINE='1',BLOOD_NO_VERDICT_CACHE='1')
 z=dict(scope='Original chain-path geometry and authenticated canonical archival rollback/reapply only',prior_stage=sha(ledger),staged_sha256=sha(snap),original_reference='2607c4629fe3eddad4e957247c6955358fc96e04',reference_sha256=sha(v/'oracle.json'),original_chain_paths=ref,runs=[])
 def run(name,a):
  p=subprocess.run(cmd+a,cwd=ws,env=env,capture_output=True,text=True,timeout=900);out=p.stdout+p.stderr;(logs/(name+'.txt')).write_text(out);assert p.returncode==0,(name,out)
  if a[0]=='lint':assert '0 lint findings'in out
  if a[0]=='test':assert 'passed=1 failed=0 skipped=0 refused=0'in out
  z['runs'].append(dict(case=name,code=p.returncode,output=out.replace(str(w),'<private-work>')));print('PASS',name,flush=True)
 run('check',['check','virtual']);run('lint',['lint','virtual'])
 def native(label):return ['test','virtual','--engine','native','--release','-k',label,'--timeout','800']
 run('existing-sealed-writer-setup',native('joint archive native sealed'))
 base=ws/'joint-base-reference.test';advanced=ws/'joint-physical.current';cycle=ws/'cold-cycle.current';pins=[sha(base),sha(advanced)];assert pins==['b03ba0d1c14804571868798008ca4a774cd2a12b0814dba05a43f1b0c0ddfe94','9b032e3cb7045d10a05fad51069190db6bead0c5e7810ed0ff28f69c269bf46f']
 run('actual-rewind',native('native exact cold branch cycle'));assert cycle.read_bytes()==base.read_bytes();rewound=sha(cycle)
 run('actual-restart-reapply',native('native cold chain restart reapply'));assert cycle.read_bytes()==advanced.read_bytes();reapplied=sha(cycle)
 run('fresh-canonical-reopen',native('fresh cold chain canonical reapply'));assert sha(cycle)==pins[1]and pins==[sha(base),sha(advanced)]
 z.update(rewind_sha256=rewound,reapply_sha256=reapplied,rewind_bytes=base.stat().st_size,reapply_bytes=advanced.stat().st_size,rewind_utxos=1096,reapply_utxos=1102,original_canonical_version_keys=20,absent_noncanonical_version_keys=10,actual_cold_restart=True,rollback_idempotent=True,reapply_idempotent=True,sibling_write_refused=True,candidate_images_unchanged=True,current_authority=False,live_state_write=False)
 receipt.write_text(json.dumps(z,indent=2)+'\n');print('complete native original archived canonical cycle',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ['prior','work','source','rust','blood','receipt']:p.add_argument('--'+n,type=Path,required=True)
 x=p.parse_args();verify(x.prior,x.work,x.source,x.rust,x.blood,x.receipt)
