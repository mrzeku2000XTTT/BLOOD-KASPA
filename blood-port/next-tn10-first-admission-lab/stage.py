"""Compose completed local-authority locator stage without changing it."""
import argparse,importlib.util,hashlib,shutil,sys
from pathlib import Path
H=Path(__file__).resolve().parent; L=H.parent/'next-acquisition-integration'
def replace(p,a,b):
 s=p.read_text();assert s.count(a)==1;(p).write_text(s.replace(a,b))
def stage(src,ws):
 for line in (L/'SHA256SUMS').read_text().splitlines():
  digest,path=line.split('  ');assert hashlib.sha256((L/path).read_bytes()).hexdigest()==digest
 s=importlib.util.spec_from_file_location('prior_locator',L/'stage.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);m.stage(src,ws)
 ac=ws/'native-acquire'
 shutil.copyfile(H/'proof_request.blood',ac/'proof_request.blood')
 shutil.copyfile(H/'proof_tests.blood',ac/'proof_tests.blood')
 replace(ac/'package.blood','deps:[','deps:[Dep{name:"kaspa_coinbase_reward"},Dep{name:"kaspa_header_parser"},Dep{name:"kaspa_pow"},',)
 replace(ac/'bridge.blood',' if cmd==.Some("locator-review")',' if cmd==.Some("proof-request-review"){return proof_request_command()}\n if cmd==.Some("locator-review")')
 replace(ws/'native-node/unified_entry.blood',' locator-review FRAME SHA',' proof-request-review LOCATOR SHA (read only)\\n--offline-acquire <prefix> <roster-file> <roster-sha256> locator-review FRAME SHA')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('src',type=Path);p.add_argument('ws',type=Path);a=p.parse_args();sys.dont_write_bytecode=True;stage(a.src,a.ws)
