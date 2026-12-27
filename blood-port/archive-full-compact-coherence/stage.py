#!/usr/bin/env python3
from pathlib import Path
import hashlib,subprocess,sys,json,shutil
H=Path(__file__).resolve().parent;P,O,C,S=(Path(x).resolve()for x in sys.argv[1:5]);probe='--probe'in sys.argv[5:]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(C/'PACKAGE-SHA256.txt')=='bac1252f74aa32d7feee138596122a7c11efe8f54ce16f9e3f1867292a204518'
for l in (C/'PACKAGE-SHA256.txt').read_text().splitlines():
 z,n=l.split('  ');assert sha(C/n)==z,n
subprocess.run([sys.executable,str(C/'stage.py'),str(P),str(O),str(S)]+(['--probe']if probe else[]),check=True)
shutil.copyfile(H/'full.blood',S/'app/full.blood')
shutil.copyfile(H/'tests.blood',S/'app/full_tests.blood')
z='namespace kaspa.compact_header_index\npriv fn locate(id:[u8])->Option<Location>{let k=hex(id)\n'
for c in json.loads((H/'OFFSET-RECEIPT.json').read_text())['records']:z+=f' if k=="{c["id"]}"{{return .Some(Location{{row:{c["row"]},offset:{c["frameOffset"]},width:{c["preimageBytes"]}}})}}\n'
z+=' .None\n}\n'
(S/'app/locations.blood').write_text(z)
f=S/'app/entry.blood';s=f.read_text();a=' if cmd=="lookup"{';assert s.count(a)==1
f.write_text(s.replace(a,' if cmd=="full-lookup"{return full_route(dir,g)}\n'+a)+'\n'+(H/'route.blood.part').read_text())
ledger=''.join(f'{sha(f)}  {f.relative_to(S)}\n'for f in sorted(S.rglob('*.blood')))
name='PROBE-STAGED-SHA256.txt'if probe else'STAGED-SHA256.txt'
if (H/name).exists():assert ledger==(H/name).read_text()
(S/'coherence-staged.sha256').write_text(ledger);print('full compact coherence exact staged source files',len(ledger.splitlines()))
