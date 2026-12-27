"""Offline, temporary zero-capability build of the pinned canonical dependencies."""
import argparse,json,hashlib,subprocess,os,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--upstream',type=Path,required=True);p.add_argument('--blood',default='blood');p.add_argument('--lane',choices=['small','large','both'],default='both');a=p.parse_args();H=Path(__file__).resolve().parent
assert __debug__ and '0.0.22' in subprocess.check_output([a.blood,'--version'],text=True)
for lane in (['small','large'] if a.lane=='both'else [a.lane]):
 with tempfile.TemporaryDirectory(prefix='archive-source-locator-') as tmp:
  d=Path(tmp);env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',BLOOD_PKG_CACHE=str(d/'cache'))
  for row in json.loads((H/'inputs.json').read_text()):
   raw=((a.repo if row['kind']=='repo'else H)/row['src']).read_bytes();assert hashlib.sha256(raw).hexdigest()==row['sha256'],row['src']
   f=d/row['dest'];f.parent.mkdir(exist_ok=True,parents=True);f.write_bytes(raw)
  subprocess.run(['python3','-B',str(H/'generate_tests.py'),'--upstream',str(a.upstream),'--out',str(d/'generated')],check=True)
  (d/'app/tests.blood').write_bytes((d/'generated'/(lane+'_tests.blood')).read_bytes())
  actions=[['check','app'],['lint','app']]
  if lane=='small':actions.append(['test','app','--engine','vm','--timeout','240'])
  actions.append(['test','app','--engine','native','--release','--timeout','240'])
  for args in actions:subprocess.run([a.blood,'--db',str(d/'db'),*args],cwd=d,env=env,check=True)
