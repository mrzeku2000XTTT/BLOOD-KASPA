#!/usr/bin/env python3
from pathlib import Path
import hashlib,subprocess,sys,json,shutil
H=Path(__file__).resolve().parent;P,O,V,S=(Path(x).resolve()for x in sys.argv[1:5]);probe='--probe' in sys.argv[5:]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(V/'PACKAGE-SHA256.txt')=='100365d8774663c8d83de471d36e3aabc71099f8359277bee89f3fa65dbf7cb5'
for l in (V/'PACKAGE-SHA256.txt').read_text().splitlines():
 z,n=l.split('  ');assert sha(V/n)==z,n
subprocess.run([sys.executable,str(V/'stage.py'),str(P),str(O),str(S)],check=True)
f=S/'app/review.blood';s=f.read_text()
start=s.index(' let rows:Vec<kaspa.singleton_item.Physical>');end=s.index(' let .Ok(p)=kaspa.singleton_item.read_plan(l,q)',start)
body=s[start:end];assert body.endswith(' let q=kaspa.singleton_item.Snapshot{cache:.None,rows,decodes:claims}\n')
body=body.replace(' let q=kaspa.singleton_item.Snapshot{cache:.None,rows,decodes:claims}\n',' kaspa.singleton_item.Snapshot{cache:.None,rows,decodes:claims}\n')
f.write_text(s[:start]+' let q=typed_snapshot(s)\n'+s[end:]+'\npriv fn typed_snapshot(s:kaspa.persist.Snapshot)->kaspa.singleton_item.Snapshot{\n'+body+'}\n')
shutil.copyfile(H/'eager.blood',S/'app/eager.blood')
# Immutable exact record pairs, generated only from verified previous
# source-derived independent reference package. No raw output lookup;
# all runtime values are parsed/projected in native Blood.
cases=json.loads((V/'REFERENCE-RECEIPT.json').read_text())['cases']; pairs=[]
for c in cases:
 r=hashlib.sha256(bytes.fromhex(c['raw'])).hexdigest();p=hashlib.sha256(bytes.fromhex(c['projected'])).hexdigest()
 pairs.append(('Legacy' if c['legacy']else 'Live',r,p))
 if c['legacy']:pairs.append(('Live',p,p))
pairs=sorted(set(pairs))
s='namespace kaspa.singleton_history\npriv fn fixture_pair(o:kaspa.singleton_item.Origin,r:[u8],p:[u8])->bool{\n let a=vhex(r);let b=vhex(p)\n'
s+=' return '+'||\n '.join(f'(o==.{o}&&a=="{r}"&&b=="{p}")'for o,r,p in pairs)+'\n}\n'
s+='test "fixture allowlist rejects unknown typed source or projected row"{\n assert !fixture_pair(.Legacy,Vec.filled(32,0u8),Vec.filled(32,0u8))\n assert !fixture_pair(.Live,Vec.filled(32,0u8),Vec.filled(32,0u8))\n}\n'
(S/'app/fixture_pairs.blood').write_text(s)
c=cases[0]
t=(H/'fixture_tests.blood.part').read_text().replace('RAW_HEX',c['raw']).replace('PROJECTED_HEX',c['projected'])
(S/'app/fixture_tests.blood').write_text(t)

f=S/'app/entry.blood';s=f.read_text();marker=' if cmd!="typed-owner-review"{return 2}'
assert s.count(marker)==1;s=s.replace(marker,' if cmd=="fixture-plan"||cmd=="fixture-apply"{return fixture_route(cmd)}\n'+marker)
f.write_text(s+'\n'+(H/'route.blood.part').read_text())
if probe:
 f=S/'storage-journal/disk.blood';s=f.read_text();a='std.sys.Fs.sync(fd,std.os.SyncMode.Stable)?';assert s.count(a)==1
 f.write_text(s.replace(a,a+'\n'+(O/'barrier.blood.part').read_text()))
ledger=''.join(f'{sha(f)}  {f.relative_to(S)}\n'for f in sorted(S.rglob('*.blood')))
name='PROBE-STAGED-SHA256.txt'if probe else'STAGED-SHA256.txt'
if (H/name).exists():assert ledger==(H/name).read_text()
(S/'fixture-staged.sha256').write_text(ledger);print('fixture stage',len(ledger.splitlines()),'Blood files')
