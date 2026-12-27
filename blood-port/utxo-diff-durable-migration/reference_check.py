#!/usr/bin/env python3
"""Re-extract original Rust source and the physical byte oracle; compile too if explicitly given a local rustc."""
from pathlib import Path
import importlib.util,hashlib,json,sys,subprocess,os
P,R,S=(Path(x).resolve()for x in sys.argv[1:4])
h=lambda b:hashlib.sha256(b).hexdigest()
for line in (Path(__file__).resolve().parent/'UPSTREAM-SHA256.txt').read_text().splitlines():
 z,n=line.split('  ');assert h((P/n).read_bytes())==z,n
spec=importlib.util.spec_from_file_location('frozen_oracle',P/'utxo-diff-versioned-batch/generate.py')
g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
expect=json.loads((P/'utxo-diff-versioned-batch/oracle.json').read_text())
def pinned(n):
 root=P.parent if n.startswith('blood-port/') else R
 b=(root/n).read_bytes();assert h(b)==g.PINS[n],n;return b.decode()
g.text=pinned
assert subprocess.check_output(['git','-C',R,'rev-parse','HEAD'],text=True).strip()=='2607c4629fe3eddad4e957247c6955358fc96e04'
assert subprocess.check_output(['git','-C',P,'rev-parse','HEAD'],text=True).strip()=='af165877c1a14147f301f0ef1d7136371c74806b'
extraction=g.stage(S);assert extraction==expect['extracted_source_sha256']
i,e,rows=g.oracle();assert h(i)==expect['input_sha256'] and h(e)==expect['original_output_sha256'] and rows==expect['cases']
compiled=False
if len(sys.argv)==5:
 r=Path(sys.argv[4]).resolve();subprocess.run([r,'--edition=2024','-C','opt-level=1','-C','debuginfo=0',S/'reference.rs','-o',S/'oracle'],env=dict(os.environ,RUSTC_BOOTSTRAP='1'),check=True)
 out=subprocess.run([S/'oracle'],input=i,capture_output=True,check=True).stdout;assert out==e;compiled=True
print(json.dumps(dict(rust_source='2607c4629fe3eddad4e957247c6955358fc96e04',base='af165877c1a14147f301f0ef1d7136371c74806b',rust_compiled_in_this_run=compiled,original_files_count=sum(not k.startswith('blood-port/')for k in g.PINS),differential_cases=len(rows),extracted_files=extraction,original_queue_output_sha256=h(e)),sort_keys=True,indent=2))
