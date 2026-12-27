#!/usr/bin/env python3
from pathlib import Path
import subprocess,hashlib,sys,shutil
h=Path(__file__).resolve().parent
node,rust,reducer,bridge,out=map(Path,sys.argv[1:])
pins={
'stage.py':'eb18dedf78cde158664f5239ac0ac80975e632ae8e3ecf9f5e9f7f8bc7230016',
'bridge/bridge.blood':'1e5e79013c480c683e4795d8f98217331d1b4074d28efda9207f65f37a51fa86',
'bridge/actual_fixture.blood':'28b24e59d971253f2a05d76159c48c8d686ad4ad673aa4e101e8dd7a1e8f38bc',
'bridge/tests.blood':'8cf4575b341c89724b0f2eaa23a5a7e1f506734f3bf797f26875af78586b245c',
'fixture-manifest.json':'a56bf58ba64f0c0dd4fe0b8a87fb401d174caa91c9da4982e04ec699b202ec2c',
'generate_fixture.py':'a1601e44adfaab67f87ebaaeee9b7beb76f77d49f00a23c5aedf353b1741367d',
'verification.json':'f574d6ebf4d40523c56df951b569f6959795d21e5bb4073b3dceb111c3f454d1',
'SHA256SUMS':'dcfa4940720924a21a59e678c65350c2a594cbd527fb17dc3e3a8cf977686e30'}
for n,w in pins.items():
 b=(bridge/n).read_bytes();assert hashlib.sha256(b).hexdigest()==w,n;print(w,n,flush=True)
f='wallet/core/src/utxo/scan.rs'
b=subprocess.check_output(['git','-C',str(rust),'show','2607c4629fe3eddad4e957247c6955358fc96e04:'+f])
want='c196bd1ac2a6fe6449b33484538000e7370f85e772192291aac0e52763b7e86a'
assert hashlib.sha256(b).hexdigest()==want;print(want,f,flush=True)
subprocess.run([sys.executable,str(bridge/'stage.py'),str(node),str(rust),str(reducer),str(out)],check=True)
for d in ('bridge','reducer'):
 for f in (h/(d+'-overlay')).glob('*.blood'):shutil.copyfile(f,out/d/f.name)
