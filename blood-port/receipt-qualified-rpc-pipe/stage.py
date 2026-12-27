"""Reuse exact existing dispatch owner, add only bounded local pipe consumer."""
import argparse,hashlib,pathlib as P,runpy,shutil
H=P.Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stage(root,accepted,join,partition,prior,crash,query,rpc,dispatch,d,cli=True):
 for line in (H/'DISPATCH-PRIOR-SHA256.txt').read_text().splitlines():
  pin,name=line.split('  ');assert sha(dispatch/name)==pin,name
 runpy.run_path(str(dispatch/'stage.py'),run_name='prior_dispatch')['stage'](root,accepted,join,partition,prior,crash,query,rpc,d,cli)
 shutil.copyfile(H/'pipe_transport.blood',d/'rpc-parity/pipe_transport.blood')
 shutil.copyfile(H/'pipe_tests.blood',d/'rpc-parity/pipe_tests.blood')
 if cli:
  (d/'rpc-parity/local_dispatch.blood').write_text((H/'pipe_cli.blood.entry').read_text())
 else:
  p=d/'rpc-parity/package.blood';s=p.read_text();assert s.count('caps:[.Fs]')==3,s
  # Only owner requires Stdio for the pipe consumer. Archive dep stays Fs.
  p.write_text(s.replace('caps:[.Fs]','caps:[.Fs,.Stdio]',1))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('dest',type=P.Path)
 for n in ('blood-port','accepted','join','partition','prior','crash','query','rpc','dispatch'):p.add_argument('--'+n,type=P.Path,required=True)
 p.add_argument('--owner-only',action='store_true');a=p.parse_args()
 stage(*(getattr(a,n).resolve() for n in ('blood_port','accepted','join','partition','prior','crash','query','rpc','dispatch','dest')),not a.owner_only)
