#!/usr/bin/env python3
"""Recreate source-only staging from immutable shared restored PR19 source."""
import argparse, pathlib, hashlib, json, shutil
D=pathlib.Path(__file__).resolve().parent;P=argparse.ArgumentParser()
P.add_argument('--port-root',type=pathlib.Path,required=True);P.add_argument('--stage',type=pathlib.Path,required=True);a=P.parse_args()
src=a.port_root;dst=a.stage;dst.mkdir(exist_ok=True);assert not any(dst.iterdir())
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
names=['peer-block-body-transport/body','peer-block-body-transport/deps/transaction-codec','peer-block-body-transport/deps/merkle','peer-block-body-transport/deps/peer-header/transport','peer-block-body-transport/deps/peer-header/deps/header-parser','peer-message-stream/stream','peer-message-stream/deps/peer-handshake','peer-message-stream/deps/p2p-codec','peer-message-stream/deps/grpc-record','peer-sync-messages','next-tn10-ibd-header-progression','next-tn10-ibd-body-progression','peer-pruning-wire-sync/core','pruning-trusted-data-transport','pruning-utxo-import','storage-codec','storage-value','utxo-state','utxo-persistence','utxo-commitment']
for pkg,want in [('next-tn10-ibd-header-progression','e8ed03b3575d933bb79feda386484eba3bbe875c2692d1dbc7b6883f18c94212'),('next-tn10-ibd-body-progression','009b39bcb4955dbaf731c283059fa1bc52ea685e90b007ae20cb49997d6cfab0')]:
 assert sha(src/pkg/'SHA256SUMS')==want
 for line in (src/pkg/'SHA256SUMS').read_text().splitlines():
  dig,n=line.split('  ');assert sha(src/pkg/n)==dig
pins={};paths=[]
for name in names:
 out=dst/name;out.mkdir(parents=True);paths.append(name)
 for f in (src/name).glob('*.blood'):
  if 'test' in f.name or 'fixture' in f.name or 'vector' in f.name:continue
  shutil.copyfile(f,out/f.name);assert sha(f)==sha(out/f.name);pins[name+'/'+f.name]=sha(f)
for line in (src/'peer-block-body-transport/SNAPSHOTS.sha256').read_text().splitlines():
 digest,copy,original=line.split('  ');d=src/'peer-block-body-transport';assert sha(d/copy)==digest and (d/copy).read_bytes()==(d/original).read_bytes()
out=dst/'adapter';out.mkdir();paths.append('adapter')
for f in D.glob('*.blood'):
 shutil.copyfile(f,out/f.name);pins['adapter/'+f.name]=sha(f)
(dst/'workspace.blood').write_text('Workspace { members: '+json.dumps(paths)+' }\n')
(dst/'RECOVERED-STAGE.json').write_text(json.dumps(pins,indent=2)+'\n')
assert pins['adapter/flow.blood']=='d88493190237034155bc2ec6525ceb42c0a2ef3ad4e506e52c9f51f27548f385'
assert pins['adapter/package.blood']=='a50cfae5afc5461cf15cf182f2436b4846ec24c2ef169544f16312ad5cb73693'
print('recovery staging source pins',len(pins))
