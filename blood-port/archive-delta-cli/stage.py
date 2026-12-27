#!/usr/bin/env python3
"""Stage exact previously verified typed reconciler on private source copies."""
from pathlib import Path
import subprocess,sys,hashlib,shutil
H=Path(__file__).resolve().parent;P,R,S=(Path(x).resolve()for x in sys.argv[1:])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(R/'PACKAGE-SHA256.txt')=='7da5c077b7b91b094b4127697904e1399b54d50c7235ea24dfbc7b22861a1ddb'
for l in (R/'PACKAGE-SHA256.txt').read_text().splitlines():
 z,n=l.split('  ');assert sha(R/n)==z,n
subprocess.run([sys.executable,str(R/'stage.py'),str(P),str(S)],check=True)
W=S/'workspace';j=W/'joint'
# Remove only previous test-only driver and hardcoded absolute fixture path 
# in isolated staging, keep all actual typed authority and storage code.
(j/'driver.blood').unlink();(j/'fixture_path.blood').unlink()
# Test fixture oracle is not loaded by the CLI package. It is exclusively
# used by the external independent Python verifier.
f=j/'package.blood';t=f.read_text();assert t.count('Dep{name:"kaspa_archive_selected_oracle"},')==1
f.write_text(t.replace('Dep{name:"kaspa_archive_selected_oracle"},',''))
f=W/'workspace.blood';t=f.read_text();assert t.count(',"chain-oracle"')==1
f.write_text(t.replace(',"chain-oracle"',''))
f=j/'fixture.blood';s=f.read_text();assert s.count('fixture()->')==1 and s.count('fixture_path()')==1
f.write_text(s.replace('fixture()->','fixture(path:str)->').replace('fixture_path()','path'))
for n in ('cursor.blood','query.blood','cursor_tests.blood'):shutil.copyfile(H/n,j/n)
manifest=''.join(f'{sha(p)}  {p.relative_to(W)}\n'for p in sorted(W.rglob('*.blood')))
out=H/'STAGED-SHA256.txt'
if out.exists():assert manifest==out.read_text()
(S/'cli-staged.sha256').write_text(manifest)
print('new canonical native archive delta CLI stage',len(manifest.splitlines()))
