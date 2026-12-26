#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,shutil,re
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-dynamic-joint-rpc-stats'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def exact(p,h):assert sha(p)==h,(p,sha(p));return p
def rep(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def ledger(root):return ''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file())
def overlay(root,record=False):
 exact(OLD/'STAGED-SHA256.txt','5e25cfae123b5b261dc281ad0da21699483b34267101d01ff4e6dc2df008b852');assert ledger(root)==(OLD/'STAGED-SHA256.txt').read_text()
 # Reuse exact earlier tested public address codec, no secret signer or
 # wallet runtime. Make internal pure helper visibility explicit.
 a=root/'rpc-public-address';a.mkdir();src=exact(P/'wallet/address.blood','5220f39990d86a9534267469d9153c96c230b58088f790c5b3f219c9875be8d9');(a/'address.blood').write_text(re.sub(r'(?m)^fn ', 'priv fn ',src.read_text()));(a/'package.blood').write_text('Package{name:"kaspa_archive_rpc_public_address",src:".",caps:[]}\n')
 f=root/'workspace.blood';f.write_text(rep(f.read_text(),'"dynamic-receiver"]','"dynamic-receiver", "rpc-public-address"]'))
 d=root/'dynamic-receiver';shutil.copyfile(H/'populated.blood',d/'joint_rpc_populated.blood')
 f=d/'package.blood';f.write_text(rep(f.read_text(),'deps:[','deps:[Dep{name:"kaspa_archive_rpc_public_address"},Dep{name:"kaspa_transaction_validation"},'))
 f=d/'joint_rpc_service.blood';s=rep(f.read_text(),'priv view:QView,priv method:str','priv view:QView,priv pop:PopTable,priv method:str')
 s=rep(s,'let response=match qdispatch(h.view,r){','let result=if r.field==1114{pop_chain(h.view,r,h.pop)}else if r.field==1124{pop_by_accepting(h.view,r,h.pop)}else{qdispatch(h.view,r)}\n  let response=match result{')
 s=rep(s,'let m=z.state.physical.marker;let method=','''let .Some(pop)=pop_table(v) else{return 2}
 mark("DYNAMIC ARCHIVE POPULATED TABLE rows=320 groups=${pop.groups} accepted=${pop.accepted} inputs=${pop.inputs} pin=${hex(pop.pin)} currentAuthority=false\\n")?
 let m=z.state.physical.marker;let method=''')
 s=rep(s,'let count=if rev==1{8u64}else{6u64}','let count=if rev==1{9u64}else{7u64}')
 s=rep(s,'QHandler{view:move v,method:method.clone(),stats_method:stats_method.clone()}','QHandler{view:move v,pop:pop.clone(),method:method.clone(),stats_method:stats_method.clone()}')
 f.write_text(s);t=ledger(root);out=H/'STAGED-SHA256.txt'
 if record:out.write_text(t)
 else:assert out.read_text()==t
 print('Exact original archived populated/RPC V2 stage',len(t.splitlines()),flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--base',type=Path,required=True);a.add_argument('--record',action='store_true');o=a.parse_args();shutil.copytree(o.base,o.stage);overlay(o.stage,o.record)
