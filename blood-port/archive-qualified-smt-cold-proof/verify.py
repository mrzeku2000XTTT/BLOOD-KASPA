"""Build from same exact frozen source as parent, independently cold-query the native writer's output."""
from pathlib import Path
import sys,runpy,hashlib,os,subprocess,shutil,json,argparse
H=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
def verify(source,parent,w,blood,receipt):
 source=source.resolve();parent=parent.resolve();w=w.resolve();blood=blood.resolve();w.mkdir(parents=True,exist_ok=False)
 def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
 parts=source/'blood-port';logs=w/'logs';logs.mkdir();ws=w/'ws';fix=w/'fixtures'
 subprocess.run(['sha256sum','-c','PACKAGE-SHA256.txt'],cwd=parent,check=True)
 runpy.run_path(str(parts/'archive-utxo-relative-anchor/fixture.py'),run_name='anchors')['gen'](fix,False)
 runpy.run_path(str(parent/'stage.py'),run_name='seal')['stage'](source,ws,fix)
 runpy.run_path(str(parent/'oracle.py'),run_name='prior_oracle')['oracle'](source,ws,fix)
 v=ws/'virtual'
 # Stage precisely the existing verified read-only proof verifier + its tiny
 # shape reader. No production source modifications or alternate verifier.
 s=parts/'kip21-smt-proof-stream/core/smt.blood';t=parts/'peer-pruning-wire-sync/core/wire.blood'
 assert sha(s)=='76c32a81df0bb7ebe019f372b4c47c6b1345462515b65cef3e741e6ad082a5c0'
 assert sha(t)=='59bab72c94077cc5b4f715946320df5571f41d40a03f0adff70fa8695a06eecc'
 (v/'query_existing_verifier.blood').write_text(s.read_text().split('// Root-only streaming Patricia-style fold')[0])
 block=t.read_text();(v/'query_existing_shape.blood').write_text('namespace kaspa.pruningwire\n'+block[block.index('@derive(Copy)\npub struct SmtProofShape'):block.index('pub fn decode_smt_metadata')])
 vecdir=w/'vectors';vecdir.mkdir();vec=runpy.run_path(str(H/'oracle.py'),run_name='independent_queries')['vectors'](source,vecdir)
 for name,src in [('query.blood',H/'query.blood'),('query_tests.blood',H/'tests.blood'),('query_vectors.blood',vecdir/'vectors.blood')]:shutil.copyfile(src,v/name)
 # Snapshot staging hashes before execution.
 snapshot=''.join(f'{sha(p)}  {p.relative_to(ws)}\n'for p in sorted(ws.rglob('*'))if p.is_file())
 (w/'STAGED-SHA256.txt').write_text(snapshot)
 cmd=['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',str(blood),'--db',str(w/'compiler-db')]
 env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
 report={'original_base':'af165877c1a14147f301f0ef1d7136371c74806b','current_main_source_comparison':'22b2906cf8908b280af64f38af77d9c31dcde30d','actual_original_reference':'2607c4629fe3eddad4e957247c6955358fc96e04','evidence':'archive skip-PoW only; exact original persisted bytes and independent mathematical proof reference','runs':[]}
 def run(label,a):
  z=subprocess.run(cmd+a,cwd=ws,env=env,capture_output=True,text=True,timeout=800);out=z.stdout+z.stderr;(logs/(label+'.txt')).write_text(out)
  assert z.returncode==0,(label,out)
  if a[0]=='test':assert 'passed=1 failed=0 skipped=0 refused=0'in out
  if label=='lint':assert '0 lint findings'in out
  report['runs'].append(dict(case=label,code=z.returncode,output=out.replace(str(w),'<private-work-root>')));print('PASS',label,flush=True)
 def test(n,vm=False):return ['test','virtual','--engine','vm'if vm else'native']+([]if vm else['--release','--show-output'])+['-k',n,'--timeout','700']
 run('check',['check','virtual']);run('lint',['lint','virtual']);run('pure-vm',test('cold query restrictions',True));run('pure-native',test('cold query restrictions'));run('sealed-native-writer',test('joint archive native sealed'))
 f=ws/'joint-physical.current';b=ws/'joint-base-reference.test'
 assert f.read_bytes()==(fix/'expected-660.bin').read_bytes() and b.read_bytes()==(fix/'expected-657.bin').read_bytes();pins=[sha(f),sha(b)]
 run('separate-cold-native-proof-reader',test('cold archived proof'))
 assert pins==[sha(f),sha(b)]
 report.update(vectors=len(vec),member_vectors=sum(x['tip']is not None for x in vec),nonmember_vectors=sum(x['tip']is None for x in vec),exact_reference_calls=len(vec)+sum(x['row']==657 for x in vec),cold_native_process=True,prior_state_bytes_unmodified=True,current_authority=False,query_vectors_sha256=sha(vecdir/'vectors.json'),stage_sha256=sha(w/'STAGED-SHA256.txt'),prior_writer_package_sha256=sha(parent/'PACKAGE-SHA256.txt'),prior_proof_reference_sha256=sha(parts/'archive-dynamic-joint-rpc-lane-proof/RUST-REFERENCE.json'))
 receipt.write_text(json.dumps(report,indent=2)+'\n')
 print('all exact archive disk proof queries',report['exact_reference_calls'],flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser()
 for f in ['source','parent','work','blood','receipt']:a.add_argument('--'+f,type=Path,required=True)
 x=a.parse_args();verify(x.source,x.parent,x.work,x.blood,x.receipt)
