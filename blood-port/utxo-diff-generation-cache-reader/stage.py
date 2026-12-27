#!/usr/bin/env python3
from pathlib import Path
import hashlib,sys,shutil,subprocess
H=Path(__file__).resolve().parent;P,M,C,S=(Path(x).resolve()for x in sys.argv[1:5])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(C/'PACKAGE-SHA256.txt')=='4cc151c4f4638811c370f8309f0ce22228ba420a88948c17c790013f82091ee6'
for l in (C/'PACKAGE-SHA256.txt').read_text().splitlines():
 z,n=l.split('  ');assert sha(C/n)==z,n
subprocess.run([sys.executable,str(C/'stage.py'),str(P),str(M),str(S),*sys.argv[5:]],check=True)
for n in ('cache.blood','cache_cli.blood','cache_tests.blood'):shutil.copyfile(H/n,S/'app'/n)
f=S/'app/entry.blood';s=f.read_text();n=' if cmd=="column-clear"'
assert s.count(n)==1
f.write_text(s.replace(n,' if cmd=="cache-session"{return cache_run(dir)}\n'+n))
ledger=''.join(f'{sha(p)}  {p.relative_to(S)}\n'for p in sorted(S.rglob('*.blood')))
out=H/('PROBE-STAGED-SHA256.txt' if '--crash-probe' in sys.argv[5:] else 'STAGED-SHA256.txt')
if out.exists():assert out.read_text()==ledger
(S/'cache-staged.sha256').write_text(ledger)
print('staged',len(ledger.splitlines()),'exact Blood files')
