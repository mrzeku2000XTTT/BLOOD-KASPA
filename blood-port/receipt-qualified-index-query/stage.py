"""Extend existing owner with read-only typed joins; no new persistent layout."""
import argparse,hashlib,pathlib as P,runpy,shutil
H=P.Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b)
def stage(root,accepted,join,partition,prior,crash,d,cli=True,writer=False):
 for line in (H/'CRASH-PRIOR-SHA256.txt').read_text().splitlines():
  pin,name=line.split('  ');assert sha(crash/name)==pin,name
 runpy.run_path(str(crash/'stage.py'),run_name='prior_crash')['stage'](root,accepted,join,partition,prior,d,False)
 p=d/'index/index.blood';s=p.read_text();s=once(s,'priv index:Index,priv states:Vec<Vec<kaspa.utxostate.Record>>','priv index:Index,priv states:Vec<Vec<kaspa.utxostate.Record>>,priv sources:Vec<kaspa.archive_context.SourceBlock>');p.write_text(s)
 p=d/'index/build.blood';s=p.read_text();s=once(s,'Verified {index:move i,states:move states}','Verified {index:move i,states:move states,sources:source.clone()}');p.write_text(s)
 p=d/'index/package.blood';s=p.read_text();s=once(s,'        Dep {name:"kaspa_archive_ordinary_replay_extended"}','        Dep {name:"kaspa_peer_block_body_transport"},Dep {name:"kaspa_archive_ordinary_replay_extended"}')
 p.write_text(s)
 shutil.copyfile(H/'read.blood',d/'index/read.blood')
 shutil.copyfile(H/'read_tests.blood',d/'index/read_tests.blood')
 if not cli:return
 p=d/'index/package.blood';s=p.read_text();s=once(s,'    caps:[.Fs]','    caps:[.Fs,.Env,.Stdio]');p.write_text(s)
 (d/'index/query_cli.blood').write_text((H/('writer.blood.entry' if writer else 'query.blood.entry')).read_text())
 # Original test vectors, not production dependency source, excluded
 # from the native entrypoint build exactly as prior crash lab.
 for pkg,names in {'budget':['legacy','vectors'],'exec':['legacy','vectors'],'guard':['vectors'],'headerbound':['join_vectors','vectors'],'lane':['legacy','vectors']}.items():
  for n in names:
   p=d/pkg/(n+'.blood');p.rename(p.with_name(n+'_tests.blood'))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('dest',type=P.Path);p.add_argument('--blood-port',type=P.Path,required=True);p.add_argument('--accepted',type=P.Path,required=True);p.add_argument('--join',type=P.Path,required=True);p.add_argument('--partition',type=P.Path,required=True);p.add_argument('--prior',type=P.Path,required=True);p.add_argument('--crash',type=P.Path,required=True);p.add_argument('--owner-only',action='store_true');p.add_argument('--writer-only',action='store_true');a=p.parse_args();stage(a.blood_port.resolve(),a.accepted.resolve(),a.join.resolve(),a.partition.resolve(),a.prior.resolve(),a.crash.resolve(),a.dest.resolve(),not a.owner_only,a.writer_only)
