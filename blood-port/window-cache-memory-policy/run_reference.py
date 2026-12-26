#!/usr/bin/env python3
from pathlib import Path
import os,argparse,subprocess,tempfile,hashlib,json
from stage_reference import stage
from fixture import generate
H=Path(__file__).resolve().parent
def run(root,write):
 root.mkdir(parents=True,exist_ok=True);stage(root,False);generate(root,False)
 subprocess.run([os.environ.get('RUSTC','rustc'),'--edition=2024','-C','opt-level=1','-C','debuginfo=0','-C','strip=symbols',str(root/'reference.rs'),'-o',str(root/'reference')],env=os.environ|{'RUSTC_BOOTSTRAP':'1'},check=True)
 subprocess.run([str(root/'reference'),str(root/'input.txt'),str(root/'output.bin')],check=True)
 b=(root/'output.bin').read_bytes();assert b==(root/'expected.bin').read_bytes()
 f=json.loads((H/'FIXTURES.json').read_text());r=dict(original_cases=f['builder_cases']+f['window_budget_cases']+f['operations'],builder_cases=f['builder_cases'],window_budget_cases=f['window_budget_cases'],transitions=f['operations'],exact_output_sha256=hashlib.sha256(b).hexdigest(),source_scope='original compiled cache builder and cache method bodies; std controlled random and IndexMap adapters; actual original budget expressions')
 z=json.dumps(r,sort_keys=True,indent=2)+'\n'
 if write:(H/'RUST-REFERENCE.json').write_text(z)
 else:assert z==(H/'RUST-REFERENCE.json').read_text()
 print('compiled original cache resource differential',r)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--keep',type=Path);a.add_argument('--write',action='store_true');x=a.parse_args()
 if x.keep:run(x.keep.resolve(),x.write)
 else:
  with tempfile.TemporaryDirectory(prefix='window-cache-memory-rust-',dir=os.environ.get('TMPDIR'))as t:run(Path(t),x.write)
