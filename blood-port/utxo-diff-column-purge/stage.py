#!/usr/bin/env python3
from pathlib import Path
import hashlib,sys,subprocess,shutil
H=Path(__file__).resolve().parent
P,R,S=(Path(x).resolve()for x in sys.argv[1:4])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(R/'PACKAGE-SHA256.txt')=='112c82c28c80d0f5c1a150fff5850ce70c17c5e68316c0c7ddd3430894ad828b'
for l in (R/'PACKAGE-SHA256.txt').read_text().splitlines():
 z,n=l.split('  ');assert sha(R/n)==z,n
subprocess.run([sys.executable,str(R/'stage.py'),str(P),str(S),*sys.argv[4:]],check=True)
for n in ('column.blood','column_cli.blood','column_tests.blood'):shutil.copyfile(H/n,S/'app'/n)
f=S/'app/entry.blood';t=f.read_text();n=' if cmd=="status"'
assert t.count(n)==1
t=t.replace(n,' if cmd=="column-clear"||cmd=="column-clear-plan"||cmd=="column-page"{return c_cli(cmd,dir)}\n'+n)
f.write_text(t)
s=S/'app/package.blood';p=s.read_text();assert p.count('deps:[')==1
s.write_text(p.replace('deps:[','deps:[Dep{name:"kaspa_versioned_store_keys",caps:[]},'))
manifest=''.join(f'{sha(x)}  {x.relative_to(S)}\n'for x in sorted(S.rglob('*.blood')))
pin=H/('PROBE-STAGED-SHA256.txt' if '--crash-probe' in sys.argv[4:] else 'STAGED-SHA256.txt')
if pin.exists():assert manifest==pin.read_text()
(S/'staged.sha256').write_text(manifest)
print('staged',len(manifest.splitlines()),'exact source files')
