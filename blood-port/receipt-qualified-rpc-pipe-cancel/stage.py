"""Add complete local response receiver to exact prior unchanged pipe owner."""
import argparse,hashlib,pathlib as P,runpy,shutil
H=P.Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stage(root,accepted,join,partition,prior,crash,query,rpc,dispatch,pipe,d,cli=True,receiver=False):
 for line in (H/'PIPE-PRIOR-SHA256.txt').read_text().splitlines():
  pin,name=line.split('  ');assert sha(pipe/name)==pin,name
 runpy.run_path(str(pipe/'stage.py'),run_name='prior_pipe')['stage'](root,accepted,join,partition,prior,crash,query,rpc,dispatch,d,cli)
 shutil.copyfile(H/'pipe_receive.blood',d/'rpc-parity/pipe_receive.blood')
 shutil.copyfile(H/'receive_tests.blood',d/'rpc-parity/receive_tests.blood')
 if cli and receiver:
  (d/'rpc-parity/local_dispatch.blood').write_text((H/'receiver_cli.blood.entry').read_text())
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('dest',type=P.Path)
 for n in ('blood-port','accepted','join','partition','prior','crash','query','rpc','dispatch','pipe'):p.add_argument('--'+n,type=P.Path,required=True)
 p.add_argument('--owner-only',action='store_true');p.add_argument('--receiver-only',action='store_true');a=p.parse_args()
 stage(*(getattr(a,n).resolve() for n in ('blood_port','accepted','join','partition','prior','crash','query','rpc','dispatch','pipe','dest')),not a.owner_only,a.receiver_only)
