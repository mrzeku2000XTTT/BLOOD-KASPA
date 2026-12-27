"""Only add official scoped v2 NONE query to prior exact dispatcher."""
import argparse,hashlib,pathlib as P,runpy,shutil
H=P.Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stage(root,accepted,join,partition,prior,crash,query,rpc,dispatch,reward,color,d,cli=True):
 for line in (H/'COLOR-PRIOR-SHA256.txt').read_text().splitlines():
  pin,name=line.split('  ');assert sha(color/name)==pin,name
 runpy.run_path(str(color/'stage.py'),run_name='prior_color')['stage'](root,accepted,join,partition,prior,crash,query,rpc,dispatch,reward,d,cli)
 for f in ('chain_v2.blood','chain_v2_tests.blood'):shutil.copyfile(H/f,d/'index'/f)
 p=d/'index/rpc_join.blood';s=p.read_text();old=' if r.field==1110{'
 assert s.count(old)==1
 p.write_text(s.replace(old,''' if r.field==1114{return archive_chain_v2(s,r)}
'''+old))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('dest',type=P.Path)
 for n in ('blood-port','accepted','join','partition','prior','crash','query','rpc','dispatch','reward','color'):p.add_argument('--'+n,type=P.Path,required=True)
 p.add_argument('--owner-only',action='store_true');a=p.parse_args()
 stage(*(getattr(a,n).resolve() for n in ('blood_port','accepted','join','partition','prior','crash','query','rpc','dispatch','reward','color','dest')),not a.owner_only)
