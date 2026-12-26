#!/usr/bin/env python3
"""Add one typed joint chain-map generation to existing full archive engine.
Only modifies a fresh staging workspace; prior source files stay unchanged.
"""
from pathlib import Path
import hashlib,shutil,sys
H=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def one(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b)
def stage(root):
 root=Path(root)
 x=root/'continuous'/'replay.blood'
 old=x.read_bytes()
 assert sha(old)=='13efec955672f26e37d025df39472a7fd4bb8c9e57187cbd051ae5d93d680ec2'
 s=old.decode()
 # This exact previous compiler-tested replay is unchanged except extra
 # retention. No selected-parent, transaction, root or sequence rule change.
 s=one(s,'priv fn keep(row:u64)->bool{','priv fn keep(row:u64,extra:[u64])->bool{\n    if extra.contains(row){return true}')
 # slice lacks contains: explicit order-independent finite values.
 s=one(s,'if extra.contains(row){return true}','for n in extra{if n==row{return true}}')
 sig='pub fn replay(seed:kaspa.genesis_bootstrap.Bootstrap,source:Vec<kaspa.archive_context.SourceBlock>)->Result<Proof,Error>{'
 s=one(s,sig,sig+'\n    replay_with_retained(seed,source,[])\n}\npub fn replay_with_retained(seed:kaspa.genesis_bootstrap.Bootstrap,source:Vec<kaspa.archive_context.SourceBlock>,extra:[u64])->Result<Proof,Error>{\n    if extra.len()>10{return .Err(.Bounds)}\n    for i in 0..extra.len(){if extra[i]<321||extra[i]>END||(i>0&&extra[i]<=extra[i-1]){return .Err(.Bounds)}}')
 assert s.count('keep(row)')==2 and s.count('keep(sp)')==1
 s=s.replace('keep(row)','keep(row,extra)').replace('keep(sp)','keep(sp,extra)')
 x.write_text(s)
 d=root/'archive-full-disk'
 assert sha((d/'full_adapter.blood').read_bytes())==sha((H.parent/'archive-full-durable-storage'/'adapter.blood').read_bytes())
 p=d/'package.blood'
 p.write_text(one(p.read_text(),'deps:[','deps:[Dep{name:"kaspa_genesis_bootstrap"},'))
 shutil.copyfile(H/'chain.blood',d/'chain.blood')
 print('Staged original full replay + optional bounded additional retention; existing typed disk engine + one selected map pointer.',flush=True)
if __name__=='__main__':stage(sys.argv[1])
