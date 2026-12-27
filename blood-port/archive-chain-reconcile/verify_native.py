#!/usr/bin/env python3
"""Run actual native full replay + typed readers; verify entire durable tree against independent archived receipts."""
from pathlib import Path
import hashlib,json,base64,gzip,sys,subprocess,threading
E,P,S=(Path(x).resolve()for x in sys.argv[1:4])
assert [v.split(':')[0].strip()for v in Path('/proc/net/dev').read_text().splitlines()[2:]]==['lo']
assert all(x.split()[0]=='lo'for x in Path('/proc/net/route').read_text().splitlines()[1:]if x.strip())
S.mkdir(mode=0o700)
run = subprocess.Popen([E,S/'arch'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
lines=[];timer=threading.Timer(900,run.kill);timer.start()
try:
 for l in run.stdout:
  lines.append(l.rstrip('\n'));print(l.rstrip('\n'),flush=True)
 assert run.wait(timeout=30)==0,run.returncode
finally:
 timer.cancel()
 if run.poll() is None:run.kill();run.wait()
route=[692,691,695,691,692,802]
expected=['FULL_5000_VERIFIED']
for i,n in enumerate(route):
 expected.extend(f'PAIR {j} {i} {route[j]} {n}'for j in range(i+1));expected.append(f'GENERATION {i} {n}')
expected.extend(['INTERMEDIATE_LINEAGE_CORRUPTION_REFUSED_2','SEALED_DELTA_ALL_21'])
assert lines==expected,lines
h=lambda b:hashlib.sha256(b).hexdigest()
raw=gzip.decompress(base64.b64decode((P/'archive-full-selected-chain-regression-oracle/source-receipt.json.gz.b64').read_bytes()))
assert h(raw)=='5018cd4c961b50fe454d7de1415db6b5d3c814a9b1661b6eb6a15c3836983870'
oracle=json.loads(raw)
# Independent physical oracle preserves hashes of every immutable file.
old=json.loads((P/'archive-joint-physical-crash-lab/oracle.json').read_text())
assert old['source_oracle_sha256']==h((P/'archive-full-selected-chain-regression-oracle/source-receipt.json.gz.b64').read_bytes()),old['source_oracle_sha256']
print('physical oracle keys',list(old),flush=True)
# Derive actual byte-map against the old frozen 251 immutable object receipt.
# The oracle supplies actual expected file names or object roles. Strict compare.
actual={p.name.removeprefix('arch-'):h(p.read_bytes())for p in S.iterdir()if p.is_file()}
assert all(p.name.startswith('arch-')for p in S.iterdir())
expected=dict(old["objects"])
expected['active.manifest']=old['generations'][-1]["joint"]
assert actual==expected,(set(expected)-set(actual),set(actual)-set(expected),[(k,v,actual.get(k))for k,v in expected.items()if actual.get(k)!=v][:5])
receipt=dict(archive_only=True,current_admission=False,native_full_rows=5000,joint_generations=6,typed_endpoint_delta_pairs=21,page_sizes=[5,128],physical_files=len(actual),physical_hashes=actual,expected_refusal_count=21*4+6*2+5*2+2,route=route,all_exact=True)
(S/'verification.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n')
print('ALL_EXACT',len(actual),'native physical files; 21 typed baseline/current endpoint delta pairs')
