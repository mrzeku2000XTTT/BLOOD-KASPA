#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,os,shutil,subprocess,tempfile,json
H=Path(__file__).resolve().parent
def main():
 a=argparse.ArgumentParser();a.add_argument('--engine',choices=['vm','native'],required=True);a.add_argument('--fixture',type=Path);x=a.parse_args()
 B=os.environ.get('BLOOD','blood');os.environ.update(BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
 with tempfile.TemporaryDirectory(prefix='blood-varying-window-',dir=os.environ.get('TMPDIR'))as t:
  root=Path(t);p=root/'window';p.mkdir()
  for f in ['window.blood','controls.blood']+(['native_tests.blood']if x.engine=='native'else[]):shutil.copyfile(H/f,p/f)
  caps='[.Fs]'if x.engine=='native'else '[]'
  (p/'package.blood').write_text(f'Package{{name:"kaspa_varying_window",src:".",caps:{caps}}}\n')
  (root/'workspace.blood').write_text('Workspace{members:["window"],toolchain:"0.0.22"}\n')
  if x.engine=='native':
   b=x.fixture.read_bytes();assert hashlib.sha256(b).hexdigest()==json.loads((H/'FIXTURES.json').read_text())['blood_fixture_sha256'];(root/'fixture.bin').write_bytes(b)
  for cmd in [('check','window'),('lint','window'),('test','window','--engine',x.engine,'--timeout','300')]:subprocess.run([B,*cmd],cwd=root,check=True)
if __name__=='__main__':main()
