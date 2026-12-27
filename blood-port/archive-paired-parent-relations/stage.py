#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,sys,subprocess,shutil
H=Path(__file__).resolve().parent;P,O,C,F,S=(Path(x).resolve()for x in sys.argv[1:6]);probe='--probe'in sys.argv[6:]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(F/'PACKAGE-SHA256.txt')=='022f285a979043152696a882390e694e789c027d59a9c705701456f40bc2af05'
for l in (F/'PACKAGE-SHA256.txt').read_text().splitlines():
 z,n=l.split('  ');assert sha(F/n)==z,n
subprocess.run([sys.executable,str(F/'stage.py'),str(P),str(O),str(C),str(S)]+(['--probe']if probe else[]),check=True)
# Same exact KBHCDAT1 physical checkpoint, journal, owner paths and
# generations; accept paired original relation keys as additive row
# type on that private store. Old compact-only snapshots still valid.
f=S/'utxo-persistence/codec.blood';s=f.read_text();a='priv fn valid(row:Row)->bool{return row.key.len()==33&&row.key[0]==9&&row.value.len()==28}'
assert s.count(a)==1;s=s.replace(a,'''priv fn valid(row:Row)->bool{
 if row.key.len()==33&&row.key[0]==9&&row.value.len()==28{return true}
 if row.key.len()!=34||row.value.len()<40||row.value.len()>4104{return false}
 return (row.key[0]==18&&row.key[1]==0)||(row.key[0]==17&&row.key[1]==18)
}''');f.write_text(s)
f=S/'app/index.blood';s=f.read_text();a=s.index('priv fn valid_image(');b=s.index('// Validate all acknowledged',a)
s=s[:a]+'priv fn valid_image(s:kaspa.persist.Snapshot)->bool{relation_valid(s)}\n'+s[b:]
assert s.count('r.current.frames>13')==1;s=s.replace('r.current.frames>13','r.current.frames>18');f.write_text(s)
shutil.copyfile(H/'relations.blood',S/'app/relations.blood')
shutil.copyfile(H/'tests.blood',S/'app/relation_tests.blood')
z='namespace kaspa.compact_header_index\npriv fn relations_pair(id:[u8],digest:[u8])->bool{let k=hex(id);let d=hex(digest);return '
cs=[c for c in json.loads((H/'REFERENCE-RECEIPT.json').read_text())['records']if c['complete']]
z+='||\n '.join(f'(k=="{c["id"]}"&&d=="{hashlib.sha256(bytes.fromhex(c["source_derived_value"])).hexdigest()}")'for c in cs)+'\n}\n'
(S/'app/relation_roster.blood').write_text(z)
f=S/'app/entry.blood';s=f.read_text();a=' if cmd=="full-lookup"{';assert s.count(a)==1
f.write_text(s.replace(a,' if cmd=="relation-plan"||cmd=="relation-apply"||cmd=="relation-lookup"{return relation_route(cmd,dir,g)}\n'+a)+'\n'+(H/'route.blood.part').read_text())
ledger=''.join(f'{sha(f)}  {f.relative_to(S)}\n'for f in sorted(S.rglob('*.blood')))
name='PROBE-STAGED-SHA256.txt'if probe else'STAGED-SHA256.txt'
if (H/name).exists():assert ledger==(H/name).read_text()
(S/'relation-staged.sha256').write_text(ledger);print('exact relation stage',len(ledger.splitlines()))
