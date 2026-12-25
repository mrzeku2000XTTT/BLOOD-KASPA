"""Apply verified DAG context to a frozen terminal-progression source stage."""
import argparse,hashlib,importlib.util,json,re,shutil,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;PORT=HERE.parent
PINS={
 'next-tn10-proof-cli-integration/stage.py':'0f7af4e4290c47d94bf47f1baaa33640ee14fabfc589f4a9442d7b0414fd4079',
 'next-tn10-proof-cli-integration/progression.blood':'b06ea4f636bdeb1929bd64681814d5728848051641229b25fe2f12b01da54b49',
 'next-tn10-dag-context-integration/overlay.py':'24031bac87317885e70adea76d6e7c514a995ebf12a7678feacd0347b7deb22e',
 'next-tn10-dag-context-integration/review.blood':'ebf5e3d59623b41da0fa764b507ce2ee37d3ed64a6cb263a347e5c09ef802bf4',
}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ledger(root):
 lines=[]
 for p in sorted(root.rglob('*')):
  if p.is_file() and not any(x.startswith('.') or x=='__pycache__' for x in p.relative_to(root).parts):
   lines.append(f'{sha(p)}  {p.relative_to(root)}\n')
 return hashlib.sha256(''.join(lines).encode()).hexdigest()
def load(name,file):
 sys.path.insert(0,str(file.parent))
 try:
  spec=importlib.util.spec_from_file_location(name,file);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
 finally:sys.path.pop(0)
def stage(source,workspace,prior=None):
 for n,h in PINS.items():assert sha(PORT/n)==h,n
 if prior is None:
  load('prior_proof_progression',PORT/'next-tn10-proof-cli-integration/stage.py').stage(source,workspace)
 else:
  before=ledger(prior);shutil.copytree(prior,workspace,ignore=shutil.ignore_patterns('.blood','__pycache__','*.pyc','.git'))
  assert before==ledger(workspace)==ledger(prior),'prior stage changed'
 assert sha(workspace/'native-acquire/proof_progression.blood')==PINS['next-tn10-proof-cli-integration/progression.blood']
 old=ledger(workspace)
 # Terminal stage emits compact manifest spacing; normalize only this
 # isolated copy for the previously verified overlay's exact anchors.
 f=workspace/'workspace.blood';m=f.read_text()
 hit=re.search(r'members:\s*(\[[^\]]*\])\s*,\s*toolchain:\s*"(0\.0\.22)"',m)
 assert hit,'unexpected workspace manifest'
 members=json.loads(hit[1]);f.write_text('Workspace { members: '+json.dumps(members)+', toolchain: "0.0.22" }\n')
 # The prior overlay imports its adjacent verify.py's checked() helper.
 # A runner can already have this directory's independent verifier loaded.
 # Isolate that module name during overlay loading, not source behavior.
 prev=sys.modules.pop('verify',None)
 try:
  overlay=load('dag_context_overlay',PORT/'next-tn10-dag-context-integration/overlay.py')
 finally:
  sys.modules.pop('verify',None)
  if prev is not None:sys.modules['verify']=prev
 overlay.install(workspace)
 new=ledger(workspace)
 assert new!=old
 if prior is not None:assert ledger(prior)==old
 return {'prior_source_ledger_sha256':old,'combined_source_ledger_sha256':new}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('workspace',type=Path);p.add_argument('--prior-stage',type=Path);a=p.parse_args()
 import json;print(json.dumps(stage(a.source,a.workspace,a.prior_stage)))
