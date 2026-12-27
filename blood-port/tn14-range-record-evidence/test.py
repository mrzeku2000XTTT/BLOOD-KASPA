"""Stage read-only sources in a temporary workspace; no network, keys, funds or daemon."""
from pathlib import Path
import tempfile,hashlib,subprocess,os,json,argparse
p=argparse.ArgumentParser();p.add_argument('--repo',required=True,type=Path);p.add_argument('--range-package',type=Path);p.add_argument('--blood',default='blood');a=p.parse_args()
here=Path(__file__).resolve().parent
roots={'repo':a.repo,'prior':a.range_package or a.repo/'blood-port/tn14-offline-range-dispatch','self':here}
with tempfile.TemporaryDirectory(prefix="tn14-range-records-") as tmp:
 d=Path(tmp);env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',BLOOD_PKG_CACHE=str(d/'cache'))
 for row in json.loads((here/'inputs.json').read_text()):
  raw=(roots[row['kind']]/row['src']).read_bytes();assert hashlib.sha256(raw).hexdigest()==row['sha256'],row['src']
  path=d/row['dest'];path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
 assert '0.0.22' in subprocess.check_output([a.blood,'--version'],text=True)
 for args in [['check','records'],['lint','records'],['test','records','--engine','vm','--timeout','240'],['test','records','--engine','native','--release','--timeout','240']]:
  subprocess.run([a.blood,'--db',str(d/'db'),*args],cwd=d,env=env,check=True)
