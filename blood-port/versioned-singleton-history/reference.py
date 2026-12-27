#!/usr/bin/env python3
"""Recompile exact existing original singleton methods, without changing either source checkout."""
from pathlib import Path
import hashlib,importlib.util,sys,subprocess,json,os
P,R,S,RC=(Path(x).resolve()for x in sys.argv[1:5]);H=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
assert subprocess.check_output(['git','-C',R,'rev-parse','HEAD'],text=True).strip()=='2607c4629fe3eddad4e957247c6955358fc96e04'
for l in (H/'UPSTREAM-SHA256.txt').read_text().splitlines():
 z,n=l.split('  ');assert sha((P/n).read_bytes())==z,n
o=Path(P/'versioned-singleton-item')
spec=importlib.util.spec_from_file_location('singleton_original',o/'generate.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
def pinned(n):
 b=(R/n).read_bytes();assert sha(b)==g.PINS[n];return b.decode()
g.text=pinned
e=g.stage(S);i,expected,records=g.oracle()
prior=json.loads((o/'oracle.json').read_text())
assert e==prior['extracted_source_sha256'] and sha(i)==prior['input_sha256'] and sha(expected)==prior['original_output_sha256'] and records==prior['cases']
subprocess.run([RC,'--edition=2024','-C','opt-level=1','-C','debuginfo=0',S/'reference.rs','-o',S/'reference'],env=dict(os.environ,RUSTC_BOOTSTRAP='1'),check=True)
native=subprocess.run([S/'reference'],input=i,capture_output=True,check=True).stdout
assert native==expected
print(json.dumps(dict(rust_commit='2607c4629fe3eddad4e957247c6955358fc96e04',rust_version=subprocess.check_output([RC,'--version'],text=True).strip(),cases=len(records),io_failures=sum(x['outcome']=='io'for x in records),source_pins=g.PINS,extract_sha256=e,output_sha256=sha(native),scope='actual original singleton method bodies and std-only synthetic fixture/stub codec; no original bincode, RocksDB or real VirtualState'),sort_keys=True,indent=2))
