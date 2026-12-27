#!/usr/bin/env python3
"""Pin the exact original source bodies; optional compile via local Rust.
PrefixRange/WriteBatch/Cache adapters are intentionally not RocksDB.
No claim that a real Rust database was opened.
"""
from pathlib import Path
import hashlib,json,subprocess,sys,os
R,S=(Path(x).resolve()for x in sys.argv[1:3]);S.mkdir()
PINS={
'database/src/access.rs':'575a7692985cf92dbf7c710c6dc0a9da15e91a1a59022b2d94159f58a6aa4bc5',
'database/src/key.rs':'7e2c01d136087b60a560bae742a8b90f147aabf605c9f3ddc9a1980363a956e2',
'database/src/registry.rs':'d5b950840bae5aa1a23ab2abb0822a9b6f8ed98249882b342eb6cc7ef11db0f8',
'database/src/writer.rs':'a49b2078bc0c3f02202d19dd3316d93d585db188534ca21b4252bab00a0ad57f',
'consensus/src/model/stores/utxo_diffs.rs':'f98f7befcb7019617e8d40765c4b375723ec50e3671e33ceb9482ea2016a790e'}
sha=lambda b:hashlib.sha256(b).hexdigest()
assert subprocess.check_output(['git','-C',R,'rev-parse','HEAD'],text=True).strip()=='2607c4629fe3eddad4e957247c6955358fc96e04'
def read(n):
 b=(R/n).read_bytes();assert sha(b)==PINS[n],n;return b.decode()
def block(s,a):
 i=s.index(a);p=s.index('{',i);d=1;j=p+1
 while d:d+=(s[j]=='{')-(s[j]=='}');j+=1
 return s[i:j]
a=block(read('database/src/access.rs'),'pub fn delete_all(')
assert 'self.cache.remove_all();' in a and 'DbKey::prefix_only(&self.prefix)' in a and 'rocksdb::PrefixRange(db_key.as_ref()).into_bounds()' in a and 'writer.delete_range(from.unwrap(), to.unwrap())?' in a
k=read('database/src/key.rs')
w=read('database/src/writer.rs')
registry=read('database/src/registry.rs')
assert 'UtxoDiffs = 25,' in registry
assert 'DatabaseStorePrefixes::UtxoDiffs' in read('consensus/src/model/stores/utxo_diffs.rs')
parts={'dbkey.rs':k[k.index('#[derive(Clone)]'):k.index('impl Display for DbKey')],
'delete.rs':'impl<TKey> CachedDbAccess<TKey>{\n'+a+'\n}\n',
'writer.rs':block(w,'pub trait DbWriter')+'\n'+w[w.index('pub struct BatchDbWriter'):w.index('impl<T: DbWriter> DbWriter for &mut T')]}
for n,b in parts.items():(S/n).write_text(b)
# Independent complete raw prefix case includes boundary neighbors that the
# existing bounded Blood snapshot schema cannot store. It is an explicit
# original physical-range assumption proof, not a native DB result.
rows=[bytes.fromhex(k)for k in ('18','18ff','19','1900','19ff','19ffff','1a','1a00','1b00','ff')]
lo=b'\x19';hi=b'\x1a'
matches=[k.hex()for k in rows if lo<=k<hi];assert matches==[k.hex()for k in rows if k.startswith(lo)]
compiled=False
if len(sys.argv)>3:
 H=Path(__file__).resolve().parent; (S/'reference.rs').write_bytes((H/'reference.rs').read_bytes())
 subprocess.run([sys.argv[3],'--edition=2024','-C','opt-level=1',S/'reference.rs','-o',S/'original'],env=dict(os.environ,RUSTC_BOOTSTRAP='1'),check=True)
 out=subprocess.check_output([S/'original'],text=True).strip()
 assert out=='19 1a 1',out
 compiled=True
print(json.dumps(dict(rust_source='2607c4629fe3eddad4e957247c6955358fc96e04',source_sha256=PINS,extracted_sha256={n:sha(b.encode())for n,b in parts.items()},original_column_prefix=25,original_bounds=['19','1a'],independent_raw_prefix_keys=[k.hex()for k in rows],expected_removed=matches,compiled_original_methods_with_stubs=compiled,rocksdb_executed=False),sort_keys=True,indent=2))
