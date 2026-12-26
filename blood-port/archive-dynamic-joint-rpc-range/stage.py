#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-dynamic-joint-rpc-body';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def exact(p,h):assert sha(p)==h,(p,sha(p));return p
def rep(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def ledger(root):return ''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file())
def overlay(root,record=False):
 exact(OLD/'STAGED-SHA256.txt','abef29cd7da35d0df38b62d55ac1fde6358f64a561b75044de0e7e51b29be7cf');assert ledger(root)==(OLD/'STAGED-SHA256.txt').read_text()
 d=root/'dynamic-receiver';shutil.copyfile(H/'range.blood',d/'joint_rpc_range.blood')
 f=d/'joint_rpc_query.blood';s=f.read_text();a=s.index(' let .Some(header)=qheader(b)');b=s.index(' let body:Vec<u8>=[];qbytes(mut body,3,block);',a)
 s=s[:a]+''' let block=match qproject(b,op.large){
  .Ok(items)=>items.clone(),.Err(.Missing)=>{return .Ok(qfailure(r,"full body unavailable in bounded archive"))},.Err(.Unsupported)=>{return .Ok(qfailure(r,"archival body version or covenant projection unsupported"))},.Err(.Identity)=>{return .Err(.Identity)},.Err(.Bounds)=>{return .Err(.Bounds)}
 }
'''+s[b:]
 s=rep(s,' if r.field!=1025&&r.field!=1029{return .Err(.Unsupported)};',' if r.field==1031{let out=qblocks(v,r)?;if out.len()>QUERY_LIMIT{return .Err(.Bounds)};return .Ok(move out)};if r.field!=1025&&r.field!=1029{return .Err(.Unsupported)};');f.write_text(s)
 f=d/'joint_rpc_service.blood';s=rep(f.read_text(),' let m=z.state.physical.marker;let method=', ''' let .Ok(g)=range_open(v) else{return 2}
 mark("DYNAMIC ARCHIVE GETBLOCKS COVERAGE sinkRow=${g.tip} prefixRows=${g.rows.len()} coverageTips=${g.tips.len()} anticoneRows=${g.anticone.len()} mergeBudget=65 currentVirtualAuthority=false\\n")?
 let m=z.state.physical.marker;let method=''')
 # Counts from independent bounded range/protobuf oracle.
 s=rep(s,'let count=if rev==1{29u64}else{4u64}','let count=if rev==1{11u64}else{8u64}')
 f.write_text(s)
 t=ledger(root);out=H/'STAGED-SHA256.txt'
 if record:out.write_text(t)
 else:assert out.read_text()==t
 print('Exact scoped archive GetBlocks staged',len(t.splitlines()),flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--base',type=Path,required=True);a.add_argument('--record',action='store_true');o=a.parse_args();shutil.copytree(o.base,o.stage);overlay(o.stage,o.record)
