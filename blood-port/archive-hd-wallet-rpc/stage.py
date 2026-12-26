#!/usr/bin/env python3
"""Overlay exact prior custom local archive-wallet RPC with public-only HD
derivation. No previous source files edited; no duplicate full replay."""
from pathlib import Path
import hashlib,importlib.util,json,shutil,sys,tempfile
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent;P=H.parent;W=P/'archive-wallet-rpc';HD=P/'wallet-hd-public'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def once(s,a,b):assert s.count(a)==1,a;return s.replace(a,b,1)
def ledger(root):
 f=sorted(x for x in root.rglob('*')if x.is_file()and '.blood'not in x.relative_to(root).parts and(x.suffix=='.blood'or x.name=='LICENSE'))
 return ''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in f)
def pins(p,h):
 assert sha(p/'SOURCE-SHA256.txt')==h
 for line in (p/'SOURCE-SHA256.txt').read_text().splitlines():
  x,n=line.split('  ',1);assert sha(p/n)==x,n
def main():
 root=Path(sys.argv[1])
 pins(W,'5622d03c51a72e7d3a1077f8383531d6e7c7043c2394817b847623727eadb93b')
 pins(HD,'8fd3c7787312d710073e1b32c149bdf882a0d35a392e472f74d3bab0e4ae41df')
 assert sha(W/'STAGED-SHA256.txt')=='10921b775ef5f82c9f65554d4a24a6b013f9917d463cbe64f1f55a55dc421c39'
 assert ledger(root)==(W/'STAGED-SHA256.txt').read_text()
 assert sha(HD/'STAGED-SHA256.txt')=='037f139f4d82edb59160f84db228ff528860b97dafb3fa380e1155489ac25dfe'
 with tempfile.TemporaryDirectory(prefix='verified-hd-stage-',dir=root.parent)as temp:
  base=Path(temp)
  load('archival_hd_source_stage',HD/'stage.py').stage(base)
  for n in ('address.blood','package.blood'):
   assert (base/'addr'/n).read_bytes()==(root/'address'/n).read_bytes(),n
  shutil.copytree(base/'hd',root/'hd-public')
 x=root/'archive-index';p=x/'package.blood';s=p.read_text()
 s=once(s,'deps:[','deps:[Dep{name:"kaspa_wallet_hd_public",caps:[.Env,.Stdio]},');p.write_text(s)
 w=x/'wire.blood';assert sha(w)=='45a8e996ccb346cd5afc4a4adf9502afb54bc9973b83aa63d0418fad9ba1bc7a'
 s=w.read_text()
 s=once(s,'Page(PageWire)}','Page(PageWire),Hd(HdWire)}')
 s=once(s,'r(5,2,false),r(6,2,false)])?','r(5,2,false),r(6,2,false),r(7,2,false)])?')
 s=once(s,'            else{\n                shape(n,[r(1,2,true),r(2,0,false),r(3,0,false),r(4,0,false),r(5,2,false)])?',
 '            else if x.number==6{\n                shape(n,[r(1,2,true),r(2,0,false),r(3,0,false),r(4,0,false),r(5,2,false)])?')
 s=once(s,'q=.Some(.Page(PageWire{addresses:read_addresses(n)?,from:uint_or(n,2,0),to:uint_or(n,3,std.u64.MAX),limit:uint_or(n,4,0),cursor:cur}))\n            }',
 'q=.Some(.Page(PageWire{addresses:read_addresses(n)?,from:uint_or(n,2,0),to:uint_or(n,3,std.u64.MAX),limit:uint_or(n,4,0),cursor:cur}))\n            }else{q=.Some(.Hd(read_hd(n)?))}')
 s=once(s,'.Page(a)=>{let .Ok(p)=page(i,a.addresses,a.from,a.to,a.limit,a.cursor) else{return .InvalidQuery};message(mut o,13,result_page(p))}',
 '.Page(a)=>{let .Ok(p)=page(i,a.addresses,a.from,a.to,a.limit,a.cursor) else{return .InvalidQuery};message(mut o,13,result_page(p))},\n        .Hd(q)=>{let .Some(v)=hd_result(i,q) else{return .InvalidQuery};message(mut o,14,v)}')
 w.write_text(s)
 for n in ('hd_query.blood','hd_rpc_tests.blood'):shutil.copyfile(H/n,x/n)
 p=root/'workspace.blood';s=p.read_text();members=json.loads(s.split('members: ',1)[1].split(', toolchain:',1)[0]);members.append('hd-public')
 p.write_text('Workspace { members: '+json.dumps(members)+', toolchain: "0.0.22" }\n')
 result=ledger(root)
 if (H/'STAGED-SHA256.txt').exists():assert result==(H/'STAGED-SHA256.txt').read_text()
 if '--write-pins'in sys.argv:(H/'STAGED-SHA256.txt').write_text(result)
 print('Verified prior native archival RPC + exact watch-only HD; new staged files',len(result.splitlines()),flush=True)
if __name__=='__main__':main()
