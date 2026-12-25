#!/usr/bin/env python3
"""New source-only same-lifecycle native witness+serving overlay."""
import argparse,hashlib,importlib.util,shutil,sys
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;W=P/'tn10-unified-witness-intake'
sys.dont_write_bytecode=True
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stage(root):
 old=load('prior_witness',W/'stage.py')
 for line in (W/'SOURCE-SHA256.txt').read_text().splitlines():
  d,n=line.split('  ');assert sha(W/n)==d
 old.stage(root)
 shutil.copyfile(H/'app/running_refresh.blood',root/'startup/running_refresh.blood')
 shutil.copyfile(H/'app/running_acquisition.blood',root/'native-acquire/running_acquisition.blood')
 shutil.copyfile(H/'app/running_tests.blood',root/'native-acquire/running_tests.blood')
 shutil.copyfile(H/'app/running_witness_service.blood',root/'native-node/running_witness_service.blood')
 f=root/'native-node/unified_entry.blood';s=f.read_text()
 n='if cmd==.Some("batch-fetch"){return isolated_fetch_command()}';assert s.count(n)==1
 f.write_text(s.replace(n,n+'\n   if cmd==.Some("run-witness-service"){return run_witness_service_command()}'))
 if (H/'STAGED-SHA256.txt').exists():
  files=sorted(x for x in root.rglob('*')if x.is_file() and '.blood' not in x.relative_to(root).parts and (x.suffix=='.blood' or x.name=='LICENSE'))
  assert ''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in files)==(H/'STAGED-SHA256.txt').read_text()
 print('Actual single-lifecycle running witness/serving overlay staged; no prior algorithms modified.',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);o=p.parse_args();o.stage.mkdir(parents=True,exist_ok=True);stage(o.stage)
