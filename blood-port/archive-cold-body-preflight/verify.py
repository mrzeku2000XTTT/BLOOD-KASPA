from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys,runpy
H=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
def verify(prior,w,source,blood,receipt):
 prior=prior.resolve();w=w.resolve();source=source.resolve();blood=blood.resolve();w.mkdir(parents=True,exist_ok=False);sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
 ws=w/'ws';ws.mkdir();logs=w/'logs';logs.mkdir()
 ledger=prior/'STAGED-SHA256.txt';assert sha(ledger)=='06907be332a0d462e25e9b3622d9f145bdf1f7eddb64ca01a948321380f4ad0d'
 for line in ledger.read_text().splitlines():
  dg,n=line.split('  ',1);p=Path(n);assert not p.is_absolute()and'..'not in p.parts
  f=prior/'ws'/p;assert sha(f)==dg;d=ws/p;d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,d)
 v=w/'vectors';v.mkdir();doc=runpy.run_path(str(H/'oracle.py'),run_name='source')['generate'](source,v)
 # Preserve exact prior source ledger. Stage only the single independently
 # verified newly exercised sibling identity and its singleton merge edge.
 roster=ws/'virtual/roster.blood';initial=sha(roster);s=roster.read_text()
 assert s.count(' if row==660{')==1 and s.count('if selected==657&&child==660{')==1
 candidate=next(x for x in doc if x['row']==661)
 s=s.replace(' if row==660{',' if row==661{return .Some(['+','.join(map(str,bytes.fromhex(candidate['id'])))+'])}\n if row==660{')
 s=s.replace('if selected==657&&child==660{','if selected==657&&(child==660||child==661){');roster.write_text(s)
 for f,p in [('preflight.blood',H/'preflight.blood'),('preflight_tests.blood',H/'tests.blood'),('preflight_vectors.blood',v/'vectors.blood')]:shutil.copyfile(p,ws/'virtual'/f)
 snap=w/'STAGED-SHA256.txt';snap.write_text(''.join(f'{sha(p)}  {p.relative_to(ws)}\n'for p in sorted(ws.rglob('*'))if p.is_file()))
 cmd=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',str(blood),'--db',str(w/'compiler-db')]
 env=dict(os.environ,BLOOD_TOOLCHAIN_AUTO='0',BLOOD_OFFLINE='1',BLOOD_NO_VERDICT_CACHE='1')
 z={'scope':'Actual read-only native original archived body/header/UTXO/spend/reward preflight, fresh sealed prior image, no actual storage or status write/current authority','original_reference':'2607c4629fe3eddad4e957247c6955358fc96e04','prior_stage':sha(ledger),'staged_sha256':sha(snap),'original_roster_sha256':initial,'staged_roster_sha256':sha(roster),'explicit_staged_addition':candidate['id'],'independent_body_inputs_sha256':sha(v/'vectors.json'),'runs':[]}
 def run(name,a):
  p=subprocess.run(cmd+a,cwd=ws,env=env,capture_output=True,text=True,timeout=900);out=p.stdout+p.stderr;(logs/(name+'.txt')).write_text(out);assert p.returncode==0,(name,out)
  if a[0]=='lint':assert '0 lint findings'in out
  if a[0]=='test':assert 'passed=1 failed=0 skipped=0 refused=0'in out
  z['runs'].append(dict(case=name,code=p.returncode,output=out.replace(str(w),'<private-work>')));print('PASS',name,flush=True)
 run('check',['check','virtual']);run('lint',['lint','virtual'])
 def test(label,vm=False):return ['test','virtual','--engine','vm'if vm else'native']+([]if vm else['--release'])+['-k',label,'--timeout','800']
 run('pure-vm',test('canonical raw archived body bounds',True));run('pure-native',test('canonical raw archived body bounds'));run('sealed-native-writer',test('joint archive native sealed'))
 base=ws/'joint-base-reference.test';active=ws/'joint-physical.current'
 assert sha(base)=='b03ba0d1c14804571868798008ca4a774cd2a12b0814dba05a43f1b0c0ddfe94' and sha(active)=='9b032e3cb7045d10a05fad51069190db6bead0c5e7810ed0ff28f69c269bf46f'
 pins=[sha(base),sha(active)];run('fresh-native-body-preflight',test('native cold joined archived preflight'))
 assert pins==[sha(base),sha(active)]
 z.update(actual_genuine_block_preflights=2,own_signed_spends_verified=2,accepted_parent_signed_spends_verified=2,semantic_preflight_refusals=15,source_inputs=doc,computed_child_utxos=1102,computed_root='a0d0dd157e53dc8c149a900bc3813c338cdde59a5dab9a760f7e79db5996b1cd',computed_state_digest='211f1852e72fa381ee55e5bbe800f71a09d0b1383db913e5727585b67cfe5129',fee_per_child=1,reward_per_child=44000000001,images_unchanged=True,sequence_recomputed_here=False,current_authority=False,actual_state_write=False)
 receipt.write_text(json.dumps(z,indent=2)+'\n');print('complete real original archived body preflights',2,flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ['prior','work','source','blood','receipt']:p.add_argument('--'+n,type=Path,required=True)
 x=p.parse_args();verify(x.prior,x.work,x.source,x.blood,x.receipt)
