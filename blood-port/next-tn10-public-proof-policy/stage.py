"""Tiny source-only offline workspace. No networking library is staged."""
import argparse,hashlib,shutil,sys
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent
DISCOVERY_PIN="81d20cf4e1980e538268635f454e20eeeddc9017931dad49b5ff3d0397195ce6"
DISCOVERY_PACKAGE_PIN="020f6386777078d231fd79229999198251480672f7bdbc9734b8f8289e37c6e6"
FILES={
 'peer-message-stream/stream/envelope.blood':('envelope/envelope.blood','dcaf7c0e90fcf3a394c07b6272ee5c2fcf97d2930124b47ee176413db139dbc9'),
 'peer-message-stream/deps/grpc-record/package.blood':('record/package.blood','9d9f160662f97dc3c025d6b5d87e28f345a8ede612326aa33d42a94b154b3c93'),
 'peer-message-stream/deps/grpc-record/record.blood':('record/record.blood','862f803c86f71048a75839c0d65976e5e484e8768bcee1c658fdcbfdc66dc32b')}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stage(ws,discovery_pin):
 ws.mkdir()
 d=P/'next-tn10-public-proof-discovery'
 assert discovery_pin==DISCOVERY_PIN and sha(d/'discovery.blood')==DISCOVERY_PIN,'Discovery source changed'
 assert sha(d/'package.blood')==DISCOVERY_PACKAGE_PIN,'Discovery package changed'
 for name,(dest,pin)in FILES.items():
  p=P/name;assert sha(p)==pin,name;q=ws/dest;q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q)
 (ws/'envelope/package.blood').write_text('Package {name:"kaspa_peer_message_stream",src:".",caps:[],deps:[Dep{name:"kaspa_grpc_record"}]}\n')
 for directory,source,names in [('discovery',d,('discovery.blood','package.blood')),('policy',H,('policy.blood','package.blood'))]:
  dest=ws/directory;dest.mkdir()
  for name in names:shutil.copyfile(source/name,dest/name)
 if (H/'tests.blood').exists():shutil.copyfile(H/'tests.blood',ws/'policy/tests.blood')
 (ws/'workspace.blood').write_text('Workspace {members:["discovery","policy","envelope","record"],toolchain:"0.0.22"}\n')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('ws',type=Path);p.add_argument('--discovery-pin',default=DISCOVERY_PIN);a=p.parse_args();sys.dont_write_bytecode=True;stage(a.ws,a.discovery_pin)
