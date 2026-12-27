#!/usr/bin/env python3
"""Compile exact original access and cache method bodies in a tiny std-only recording adapter."""
from pathlib import Path
import hashlib,json,sys,subprocess,os
H=Path(__file__).resolve().parent;R,S,RC=(Path(x).resolve()for x in sys.argv[1:4]);S.mkdir()
sha=lambda b:hashlib.sha256(b).hexdigest()
assert subprocess.check_output(['git','-C',R,'rev-parse','HEAD'],text=True).strip()=='2607c4629fe3eddad4e957247c6955358fc96e04'
pins={'database/src/key.rs':'7e2c01d136087b60a560bae742a8b90f147aabf605c9f3ddc9a1980363a956e2','database/src/access.rs':'575a7692985cf92dbf7c710c6dc0a9da15e91a1a59022b2d94159f58a6aa4bc5','database/src/writer.rs':'a49b2078bc0c3f02202d19dd3316d93d585db188534ca21b4252bab00a0ad57f','database/src/cache.rs':'46509f9f162a160cca030d392e1e33f20f25303a997c94176157c7b8e09ff5a6','database/src/registry.rs':'d5b950840bae5aa1a23ab2abb0822a9b6f8ed98249882b342eb6cc7ef11db0f8'}
def read(n):
 b=(R/n).read_bytes();assert sha(b)==pins[n];return b.decode()
def block(s,m):
 i=s.index(m);j=s.index('{',i)+1;d=1
 while d:d+=(s[j]=='{')-(s[j]=='}');j+=1
 return s[i:j]
k=read('database/src/key.rs');a=read('database/src/access.rs');c=read('database/src/cache.rs');w=read('database/src/writer.rs');assert 'UtxoDiffs = 25,' in read('database/src/registry.rs')
sources={
'dbkey.rs':k[k.index('#[derive(Clone)]'):k.index('impl Display for DbKey')],
'access.rs':'impl<TKey:Ord,TData:Clone,TLegacy> CachedDbAccess<TKey,TData,TLegacy>{\n'+'\n'.join(block(a,m)for m in ['pub fn has(&self,','pub fn read(&self,','fn read_versioned(','pub fn write(&self,','pub fn delete(&self,','fn build_write_key(','fn delete_both_layouts(','pub fn delete_all('])+'\n}\n',
'cache.rs':'impl<TKey:Ord,TData:Clone> Cache<TKey,TData>{\n'+'\n'.join(block(c,m)for m in ['pub fn get(&self,','pub fn contains_key(&self,','pub fn insert(&self,','pub fn remove(&self,','pub fn remove_all(&self)'])+'\n}\n',
'writer.rs':block(w,'pub trait DbWriter')+'\n'+w[w.index('pub struct BatchDbWriter'):w.index('impl<T: DbWriter> DbWriter for &mut T')]}
for n,v in sources.items():(S/n).write_text(v)
(S/'reference.rs').write_bytes((H/'reference.rs').read_bytes())
subprocess.run([RC,'--edition=2024','-C','opt-level=1',S/'reference.rs','-o',S/'original'],env=dict(os.environ,RUSTC_BOOTSTRAP='1'),check=True)
out=subprocess.check_output([S/'original'],text=True)
expected='''warm 2 2 2
delete 2 1 1 true
queued-read 3 2 true
clear 1 0 0 true
after-clear 4 0 false
queued-write true false 1
disabled 2 0
unknown 1 0
'''
assert out==expected,(out,expected)
print(json.dumps(dict(rust_commit='2607c4629fe3eddad4e957247c6955358fc96e04',rust_version=subprocess.check_output([RC,'--version'],text=True).strip(),source_pins=pins,extracted_pins={n:sha(x.encode())for n,x in sources.items()},compiled_original_methods=13,trace_cases=8,trace_sha256=sha(out.encode()),trace=out.splitlines(),adapter_scope='exact access/cache methods; std map/iterator/lock, stub decode and recorded WriteBatch; no RocksDB and no claim of a real Rust locking bug'),sort_keys=True,indent=2))
