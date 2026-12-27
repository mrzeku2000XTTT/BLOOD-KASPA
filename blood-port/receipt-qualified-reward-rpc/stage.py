"""Only existing index in-memory sealed receipt retention and new official
archived method in scoped dispatch. No new storage, no current change."""
import argparse,hashlib,pathlib as P,runpy,shutil
H=P.Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b)
def stage(root,accepted,join,partition,prior,crash,query,rpc,dispatch,d,cli=True):
 for line in (H/'DISPATCH-PRIOR-SHA256.txt').read_text().splitlines():
  pin,name=line.split('  ');assert sha(dispatch/name)==pin,name
 runpy.run_path(str(dispatch/'stage.py'),run_name='prior_dispatch')['stage'](root,accepted,join,partition,prior,crash,query,rpc,d,cli)
 p=d/'index/index.blood';s=p.read_text()
 s=once(s,'priv sources:Vec<kaspa.archive_context.SourceBlock>','priv sources:Vec<kaspa.archive_context.SourceBlock>,priv reward_frames:Vec<RewardFrame>')
 p.write_text(s)
 p=d/'index/build.blood';s=p.read_text()
 old='    .Ok(Verified {index:move i,states:move states,sources:source.clone()})'
 new='''    let rewards=qualify_reward_frames(proof,rows)?
    .Ok(Verified {index:move i,states:move states,sources:source.clone(),reward_frames:move rewards})'''
 p.write_text(once(s,old,new))
 for f in ('reward_receipts.blood','reward_rpc.blood','reward_tests.blood'):shutil.copyfile(H/f,d/'index'/f)
 p=d/'index/rpc_join.blood';s=p.read_text()
 old=' if r.field!=1025&&r.field!=1029{return .Err(.Unsupported)}'
 new=''' if r.field==1116{
    let out=archive_reward_rpc(s,r)?
    if out.len()>QUERY_LIMIT{return .Err(.Bounds)}
    return .Ok(move out)
 }
'''+old
 p.write_text(once(s,old,new))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('dest',type=P.Path)
 for n in ('blood-port','accepted','join','partition','prior','crash','query','rpc','dispatch'):p.add_argument('--'+n,type=P.Path,required=True)
 p.add_argument('--owner-only',action='store_true');a=p.parse_args()
 stage(*(getattr(a,n).resolve() for n in ('blood_port','accepted','join','partition','prior','crash','query','rpc','dispatch','dest')),not a.owner_only)
