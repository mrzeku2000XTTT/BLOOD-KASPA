"""Share the exact sealed historical merger traversal between two methods.
Only the established archived owner gains the color method; no current
source, persistent format, or transport policy changes."""
import argparse,hashlib,pathlib as P,runpy,shutil
H=P.Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def once(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def stage(root,accepted,join,partition,prior,crash,query,rpc,dispatch,reward,d,cli=True):
 for line in (H/'REWARD-PRIOR-SHA256.txt').read_text().splitlines():
  pin,name=line.split('  ');assert sha(reward/name)==pin,name
 runpy.run_path(str(reward/'stage.py'),run_name='prior_reward')['stage'](root,accepted,join,partition,prior,crash,query,rpc,dispatch,d,cli)
 p=d/'index/reward_receipts.blood';s=p.read_text()
 start=s.index(' let i=s.verified.index\n',s.index('pub fn get_reward_info'))
 end=s.index('       let .Ok(merger)=get_block(s,f.id)',start)
 old=s[start:end]
 assert 'for child in path{' in old and 'if f.sources[k]!=row{continue}' in old
 new=''' let .Some(sink)=block(s.verified.index,s.identity.row) else{return .Err(.Identity)}
 let .Some(own)=reward_frame(s.verified,row) else{return .Err(.Unsupported)}
 let found=find_archive_merger(s,row,id)?
 if found is .Some(m){
       let f=m.frame;let k=m.position
'''
 s=s[:start]+new+s[end:]
 s=once(s,'    }\n }\n // Known original retained block',' }\n // Known original retained block')
 p.write_text(s)
 for f in ('merger_read.blood','color_rpc.blood','color_tests.blood'):shutil.copyfile(H/f,d/'index'/f)
 p=d/'index/rpc_join.blood';s=p.read_text()
 p.write_text(once(s,' if r.field==1116{',''' if r.field==1110{
    let out=archive_color_rpc(s,r)?
    if out.len()>QUERY_LIMIT{return .Err(.Bounds)}
    return .Ok(move out)
 }
 if r.field==1116{'''))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('dest',type=P.Path)
 for n in ('blood-port','accepted','join','partition','prior','crash','query','rpc','dispatch','reward'):p.add_argument('--'+n,type=P.Path,required=True)
 p.add_argument('--owner-only',action='store_true');a=p.parse_args()
 stage(*(getattr(a,n).resolve() for n in ('blood_port','accepted','join','partition','prior','crash','query','rpc','dispatch','reward','dest')),not a.owner_only)
