#!/usr/bin/env python3
from pathlib import Path
import sys,hashlib,subprocess,shutil,json
H=Path(__file__).resolve().parent;P,O,S=(Path(x).resolve()for x in sys.argv[1:4]);probe='--probe'in sys.argv[4:]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(O/'PACKAGE-SHA256.txt')=='070b472d3207d4e864948cc9e15f3cd285e33176e4e683a7293ebbd6dd68bed6'
for l in (O/'PACKAGE-SHA256.txt').read_text().splitlines():
 z,n=l.split('  ');assert sha(O/n)==z,n
for l in (H/'HEADER-SHA256.txt').read_text().splitlines():
 z,n=l.split('  ');assert sha(P/n)==z,n
subprocess.run([sys.executable,str(O/'stage.py'),str(P),str(S)],check=True)
# Keep exact journal replay, append and retained history. Narrow key
# schema and new magic refuse any prior/production database format.
f=S/'utxo-persistence/codec.blood';s=f.read_text();a=s.index('priv fn valid(row: Row) -> bool {');b=s.index('priv fn row_size(',a)
s=s[:a]+'''priv fn valid(row:Row)->bool{return row.key.len()==33&&row.key[0]==9&&row.value.len()==28}
'''+s[b:];assert s.count('KBSGLDB1')==2;f.write_text(s.replace('KBSGLDB1','KBHCDAT1'))
for n in ('header-parser','versioned-store-keys'):
 q=S/n;q.mkdir()
 for f in (P/n).glob('*.blood'):shutil.copyfile(f,q/f.name)
# Reuse previous exact no-follow path and durable owner infrastructure;
# remove synthetic value planner and any unrelated mutation endpoints.
f=S/'app/owner.blood';s=f.read_text();a=s.index('priv fn cp(');b=s.index('priv fn live_key(',a)
common=s[:s.index('pub struct Review')].replace('namespace kaspa.singleton_history','namespace kaspa.compact_header_index')+s[a:b]+s[s.index('priv fn hex('):s.index('pub struct ColdView')]+s[s.index('pub struct RecoveryInfo'):]
common=common.replace('// Synthetic codec owner: exact original test adapter tags aa/ bb and\n// legacy wrapping+10 conversion. NOT real VirtualState serialization.','// Existing bounded filesystem/recovery owner, narrowed to archival compact-header lab only.').replace('pub fn seed(dir:','priv fn seed(dir:')
common=common.replace('KBSGLGEN','KBHCGEN1').replace('singleton-history-lab-','compact-header-index-lab-').replace('singleton.cp','header-index.cp').replace('singleton.wal','header-index.wal')
a=' guard(f)?;.Ok(Cold{';assert common.count(a)==1;common=common.replace(a,' if !validate_history(s,raw,r){return .Err(.Corrupt)}\n guard(f)?;.Ok(Cold{')
f.write_text(common)
(S/'app/owner_tests.blood').unlink()
for n in ('index.blood','entry.blood','tests.blood'):shutil.copyfile(H/n,S/'app'/n)
f=S/'app/package.blood';s=f.read_text();s=s.replace('kaspa_singleton_history','kaspa_compact_header_index').replace('kaspa.singleton_history.main','kaspa.compact_header_index.main').replace('Dep{name:"kaspa_versioned_singleton_item",caps:[]},','Dep{name:"kaspa_versioned_store_keys",caps:[]},Dep{name:"kaspa_header_parser",caps:[]},');f.write_text(s)
f=S/'workspace.blood';s=f.read_text();f.write_text(s.replace('"versioned-singleton-item",','"header-parser","versioned-store-keys",'))
cases=json.loads((H/'REFERENCE-RECEIPT.json').read_text())['records']
z='namespace kaspa.compact_header_index\n'
for func,attr in [('source_pair','source_sha'),('row_pair','value_sha')]:
 z+=f'priv fn {func}(id:[u8],digest:[u8])->bool{{let i=hex(id);let d=hex(digest);return '+'||\n '.join(f'(i=="{c["id"]}"&&d=="{c[attr]}")'for c in cases)+'\n}\n'
(S/'app/roster.blood').write_text(z)
if probe:
 f=S/'storage-journal/disk.blood';s=f.read_text();a='std.sys.Fs.sync(fd,std.os.SyncMode.Stable)?';assert s.count(a)==1;f.write_text(s.replace(a,a+'\n'+(O/'barrier.blood.part').read_text()))
ledger=''.join(f'{sha(p)}  {p.relative_to(S)}\n'for p in sorted(S.rglob('*.blood')))
name='PROBE-STAGED-SHA256.txt'if probe else'STAGED-SHA256.txt'
if (H/name).exists():assert ledger==(H/name).read_text()
(S/'compact-staged.sha256').write_text(ledger);print('compact index staged exact source files',len(ledger.splitlines()))
