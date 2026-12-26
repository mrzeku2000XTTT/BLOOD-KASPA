#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,runpy,sys,shutil,tempfile,os,subprocess,json,base64,gzip
H=Path(__file__).resolve().parent;P=H.parent
sha=lambda x:hashlib.sha256(x).hexdigest()
a=argparse.ArgumentParser();a.add_argument('--rust-stage',required=True,type=Path);a.add_argument('--engine',required=True,choices=['vm','native']);x=a.parse_args()
prior=P/'archive-contextual-depth-pruning';assert sha((prior/'stage.py').read_bytes())=='bf277360112b7d691ea0534ed09b3699c9417623bec038cea549f176ef0ed6ca';assert sha((prior/'depth.blood').read_bytes())=='5efa4079a03711a7f6f1fd13f7c58041f86ca497542a2e160a73d36afae2b4de'
subprocess.run([sys.executable,str(H/'generate_blood.py'),'--rust-stage',str(x.rust_stage.resolve()),'--check'],check=True)
B=os.environ.get('BLOOD','blood');os.environ.update(BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
with tempfile.TemporaryDirectory(prefix='blood-pruning-status-',dir=os.environ.get('TMPDIR'))as tmp:
 root=Path(tmp);runpy.run_path(str(prior/'stage.py'),run_name='prior_depth_stage')['stage'](root,native=False)
 g=root/'adapter'
 for f in ['controls.blood','native.blood','expected.blood']:(g/f).unlink()
 shutil.copyfile(H/'status_finality.blood',g/'status_finality.blood');shutil.copyfile(H/'controls.blood',g/'controls.blood')
 if x.engine=='native':
  shutil.copyfile(H/'native_tests.blood',g/'native_tests.blood')
  c=P/'scalable-pruning-proof-context'/'checkpoints';m=(c/'manifest.json').read_bytes();assert sha(m)=='3c9f27180f065e9f11b58188a94eeedb22a5409285883e89c018a931caca90a5';m=json.loads(m);parts=[]
  for v in m['chunks']:
   b=(c/v['file']).read_bytes();assert sha(b)==v['sha256'] and len(b)==v['bytes'];parts.append(b''.join(b.split()))
  raw=gzip.decompress(base64.b64decode(b''.join(parts),validate=True));assert len(raw)==m['raw_bytes'] and sha(raw)==m['raw_sha256']=='27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2'
  (root/'archive-source.bin').write_bytes(raw)
 for cmd in [('check','adapter'),('lint','adapter'),('test','adapter','--engine',x.engine,'--timeout','600')]:
  subprocess.run([B,*cmd],cwd=root,check=True)
