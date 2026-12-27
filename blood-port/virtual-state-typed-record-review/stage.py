#!/usr/bin/env python3
from pathlib import Path
import hashlib,shutil,subprocess,sys
H=Path(__file__).resolve().parent;P,O,S=(Path(x).resolve()for x in sys.argv[1:4])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(O/'PACKAGE-SHA256.txt')=='070b472d3207d4e864948cc9e15f3cd285e33176e4e683a7293ebbd6dd68bed6'
for l in (O/'PACKAGE-SHA256.txt').read_text().splitlines():
 z,n=l.split('  ');assert sha(O/n)==z,n
for l in (H/'UPSTREAM-SHA256.txt').read_text().splitlines():
 z,n=l.split('  ');assert sha(P/n)==z,n
subprocess.run([sys.executable,str(O/'stage.py'),str(P),str(S)],check=True)
for n in ('storage-value','utxo-diff-value'):
 q=S/n;q.mkdir()
 for f in (P/n).glob('*.blood'):shutil.copyfile(f,q/f.name)
f=S/'utxo-diff-value/diff.blood';f.write_text(f.read_text()+'\n'+(H/'prefix.blood.part').read_text())
for n in ('virtual.blood','review.blood','entry.blood','codec_tests.blood','vector_tests.blood'):shutil.copyfile(H/n,S/'app'/n)
f=S/'app/package.blood';s=f.read_text().replace('deps:[','deps:[Dep{name:"kaspa_utxo_diff_value",caps:[]},Dep{name:"kaspa_utxo_value_codec",caps:[]},')
f.write_text(s)
f=S/'workspace.blood';f.write_text(f.read_text().replace('],toolchain:',',"storage-value","utxo-diff-value"],toolchain:'))
ledger=''.join(f'{sha(p)}  {p.relative_to(S)}\n'for p in sorted(S.rglob('*.blood')))
if (H/'STAGED-SHA256.txt').exists():assert ledger==(H/'STAGED-SHA256.txt').read_text()
(S/'record-staged.sha256').write_text(ledger)
print('staged exact files',len(ledger.splitlines()))
