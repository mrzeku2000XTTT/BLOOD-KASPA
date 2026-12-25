"""Reproduce the one shared executable in a disposable local workspace."""
import argparse,hashlib,importlib.util,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
import stage
import verify
P=Path(__file__).resolve().parent.parent
TX_PIN='a6ce4a5d6693ac680d7227ca5824ae13d8db2cc65450a964f61c8fb125911014'
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('source',type=Path);ap.add_argument('store',type=Path)
 ap.add_argument('--prior-stage',type=Path)
 ap.add_argument('--blood',default='blood')
 ap.add_argument('--receipt',type=Path,required=True)
 args=ap.parse_args()
 sys.dont_write_bytecode=True
 with tempfile.TemporaryDirectory(prefix='tn10-unified-dag-commit-') as td:
  w=Path(td);ws=w/'ws';exe=w/'node';tmp=w/'tmp';cache=w/'cache';tmp.mkdir();cache.mkdir()
  metadata=stage.stage(args.source,ws,args.prior_stage)
  overlay=P/'next-tn10-tx-commit-cli-integration/overlay.py'
  assert hashlib.sha256(overlay.read_bytes()).hexdigest()==TX_PIN
  subprocess.run([sys.executable,'-B',overlay,ws],check=True)
  metadata['final_source_ledger_sha256']=stage.ledger(ws)
  env=dict(os.environ,TMPDIR=str(tmp),BLOOD_PKG_CACHE=str(cache),BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
  for cmd in [ ['check','native-acquire'],['lint','native-acquire'],['build','kaspa.tn10_native_node.main','--release','-o',str(exe)] ]:
   subprocess.run([args.blood,*cmd],cwd=ws,env=env,check=True)
  protoc=os.environ.get('PROTOC')or shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert protoc
  result=verify.verify(exe,args.source,args.store,w/'dag_qa',protoc)
  result['stage']=metadata
  args.receipt.write_text(json.dumps(result,indent=2)+'\n')
  # Reuse same executable for independent transaction/commit checks.
  subprocess.run([sys.executable,'-B',P/'next-tn10-tx-commit-cli-integration/verify.py',exe,args.store,args.source],check=True,env=env)
if __name__=='__main__':main()
