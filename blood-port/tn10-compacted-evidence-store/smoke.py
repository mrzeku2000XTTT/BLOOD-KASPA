#!/usr/bin/env python3
"""Actual immutable native source-window compaction. Seed original durable
row17, then disconnect it; all restore/route expansion/body advancements
use ONLY content-addressed compact store + independent actual source roster.
A real child SIGKILL occurs after fsynced expansion manifest, before pointer.
"""
import argparse,hashlib,json,select,shutil,signal,stat,subprocess,sys,time
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
a=argparse.ArgumentParser();a.add_argument('binary',type=Path);a.add_argument('old_prefix',type=Path);a.add_argument('capacity_prefix',type=Path);a.add_argument('roster',type=Path);a.add_argument('workspace',type=Path);z=a.parse_args();d=z.workspace.resolve();d.mkdir(parents=True,exist_ok=False)
b=json.loads((P/'tn10-public-capture32-adapter/fixture-manifest.json').read_text());c=json.loads((P/'tn10-durable-evidence-capacity/oracle.json').read_text());o=json.loads((H/'oracle.json').read_text());expected=o['generations'];ex=z.binary.resolve()
subprocess.run([sys.executable,str(H/'generate.py'),str(z.old_prefix),str(z.capacity_prefix)],check=True,timeout=180)
seed=d/'seed-copy';seed.mkdir();prefix=seed/'node';original={p.name:sha(p.read_bytes())for p in z.old_prefix.parent.glob('node-*')if stat.S_ISREG(p.lstat().st_mode)}
for n in original:shutil.copyfile(z.old_prefix.parent/n,seed/n)
cap_original={p.name:sha(p.read_bytes())for p in z.capacity_prefix.parent.glob('node-*')if stat.S_ISREG(p.lstat().st_mode)}
assert len(original)==109 and len(cap_original)==151
roster=d/'roster';shutil.copyfile(z.roster,roster);assert sha(roster.read_bytes())==o['roster_sha256']
# Independent pinned old producer wire and all original body addition files.
files=d/'wire';subprocess.run([sys.executable,str(P/'tn10-public-capture32-adapter/generate.py'),'--check','--emit',str(files)],check=True,timeout=180)
bodydir=d/'bodies';subprocess.run([sys.executable,str(P/'tn10-durable-evidence-capacity/generate.py'),'--emit',str(bodydir)],check=True,timeout=180)
dst=d/'compact';dst.mkdir();out=dst/'window';pointer=dst/'window-compact-active'
def tree():return {p.name:sha(p.read_bytes())for p in dst.iterdir()if p.is_file()}
def args(mode,*x):return [str(ex),mode,str(out),str(roster),o['roster_sha256'],*map(str,x)]
def run(mode,*x,bad=False):
 before=tree();r=subprocess.run(args(mode,*x),capture_output=True,text=True,timeout=420)
 if bad:
  assert r.returncode==2 and tree()==before,(mode,r.returncode,r.stdout,r.stderr);print('PASS no-write refusal',mode,r.stderr.strip(),flush=True);return r.stderr.strip()
 assert r.returncode==0,(mode,r.returncode,r.stdout,r.stderr);return json.loads(r.stdout),before
def verify(x,e):
 for k in ('compact_revision','compact_digest','original_revision','generation','catalogue','source','target','checkpoint','visible','events','evidence','source_windows','objects','headers','bodies','relay_wires','isolated','staged','input_refs','high_water','closure_pin','phase_pin','uncaptured','raw_equivalent_bytes','compact_bytes','object_bytes'):
  assert x[k]==e[k],(k,x[k],e[k],e['original_revision'])
 assert x['historical_replay_only'] and not x['current_admission_allowed']and not x['active_utxo']
 raw=pointer.read_bytes();assert raw[:8]==b'KBCPACT1'and raw[-32:].hex()==sha(raw[:40])
 f=dst/('window-compact-manifest-'+e['compact_digest']);assert sha(f.read_bytes())==e['compact_digest']and f.stat().st_size==e['manifest_bytes']
 return x
results=[];negative=[]
r=expected[0];gen=seed/('node-sync-generation-'+r['generation']);cat=seed/('node-catalog-manifest-'+r['catalogue'])
x,_=run('seed',str(prefix),r['generation'],gen,cat);results.append(verify(x,r));assert pointer.read_bytes()[8:40].hex()==r['compact_digest']
assert {p.name:sha(p.read_bytes())for p in seed.iterdir()}==original;seed.rename(d/'disconnected-original-fixture');assert not seed.exists()
print('PASS actual seeded original17; original native store disconnected before all remaining replays',flush=True)
def status(i):
 x,before=run('status');assert tree()==before;verify(x,expected[i]);assert pointer.read_bytes()[8:40].hex()==expected[i]['compact_digest'];print('PASS compact',i,'original',x['original_revision'],'source windows',x['source_windows'],'evidence',x['evidence'],'unique blobs',x['objects'],'raw',x['raw_equivalent_bytes'],'compact',x['compact_bytes'],flush=True);return x
status(0)
before=tree();zbad=subprocess.run([str(ex),'status',str(out),str(roster),'00'*32],capture_output=True,text=True,timeout=420);assert zbad.returncode==2 and tree()==before;negative.append(zbad.stderr.strip())
last=b['pairs'][-1];wire=files/f"reply{last['row']}.wire";assert sha(wire.read_bytes())==last['response_sha256']
negative.append(run('receive',wire,'00'*32,bad=True));x,_=run('receive',wire,last['response_sha256']);results.append(verify(x,expected[1]));status(1)
# Actual process writes immutable objects and expansion manifest, then
# waits at test-only publication boundary. Kill controlled child before
# real production pointer publication, not a fabricated partial record.
negative.append(run('expand',b['next_expansion_route']-1,bad=True))
old_active=pointer.read_bytes();p=subprocess.Popen(args('crash-expand',b['next_expansion_route']),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
try:
 ready,_,_=select.select([p.stdout],[],[],420);assert ready,'No durable staged response in time'
 line=p.stdout.readline().strip();assert line=='STAGED:'+expected[2]['compact_digest'],(line,p.poll())
 p.kill();p.wait(timeout=30);assert p.returncode==-signal.SIGKILL
finally:
 if p.poll()is None:p.kill();p.wait(timeout=30)
assert pointer.read_bytes()==old_active
staged=dst/('window-compact-manifest-'+expected[2]['compact_digest']);assert sha(staged.read_bytes())==expected[2]['compact_digest']
crash=dict(signal='SIGKILL',old_active=expected[1]['compact_digest'],staged_new=expected[2]['compact_digest'],staged_manifest_bytes=staged.stat().st_size)
print('PASS actual SIGKILL after immutable compact expansion staged, old pointer preserved',crash,flush=True)
status(1)
x,before=run('history',expected[2]['compact_digest']);assert tree()==before and pointer.read_bytes()==old_active;verify(x,expected[2])
# Fresh restart replays source14 and staged replies, computes same source32
# expansion without original files, existing immutable objects reused.
x,before=run('expand',b['next_expansion_route']);results.append(verify(x,expected[2]));status(2)
assert all(k in tree() and tree()[k]==v for k,v in before.items()if k!='window-compact-active')
for i,r in enumerate(c['generations'],3):
 f=bodydir/r['body_file'];assert sha(f.read_bytes())==r['body_sha256']
 if i==3:
  negative.append(run('body',r['id'],f,'00'*32,bad=True));bad=d/'bad-root';v=bytearray(f.read_bytes());v[-1]^=1;bad.write_bytes(v);negative.append(run('body',r['id'],bad,sha(v),bad=True))
 x,before=run('body',r['id'],f,r['body_sha256']);results.append(verify(x,expected[i]));status(i)
 if i==3:negative.append(run('body',r['id'],f,r['body_sha256'],bad=True))
 # Prior content remains immutable, shared objects never rewritten.
 assert all(k in tree()and tree()[k]==v for k,v in before.items()if k!='window-compact-active')
large=d/'large-body';large.write_bytes(bytes(4194305));negative.append(run('body',c['generations'][0]['id'],large,sha(large.read_bytes()),bad=True))
# Blob corruption detection: use a known referenced object in final manifest
# (all old content retained); change only the test copy, then restore exact.
obj=next(dst.glob('window-compact-object-*'));v=obj.read_bytes();q=bytearray(v);q[-1]^=1;obj.write_bytes(q);negative.append(run('status',bad=True));obj.write_bytes(v)
for i in (0,1,2,3,len(expected)-1):
 x,before=run('history',expected[i]['compact_digest']);verify(x,expected[i]);assert tree()==before
status(len(expected)-1)
assert {p.name:sha(p.read_bytes())for p in z.old_prefix.parent.glob('node-*')if p.is_file()}==original
assert {p.name:sha(p.read_bytes())for p in z.capacity_prefix.parent.glob('node-*')if p.is_file()}==cap_original
assert {p.name:sha(p.read_bytes())for p in (d/'disconnected-original-fixture').iterdir()}==original
assert len(list(dst.glob('window-compact-object-*')))==expected[-1]['all_unique_objects']and len(list(dst.glob('window-compact-manifest-*')))==len(expected)
receipt=dict(scope='Actual source-bound immutable compact window replay, source14→32 and original 65th→78th candidate evidence, no current authority.',binary_sha256=sha(ex.read_bytes()),oracle_sha256=sha((H/'oracle.json').read_bytes()),old_files_unchanged=len(original),capacity_files_unchanged=len(cap_original),original_disconnected_after_seed=True,crash=crash,negative=negative,results=results,final=results[-1],all_compact_files=tree(),total_compact_historical_bytes=sum(p.stat().st_size for p in dst.iterdir()if p.is_file()))
(d/'verification.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n');print('PASS actual independent compact17 generations, native restart source-window expansion, final78, all original files unchanged; current authority false.',flush=True)
