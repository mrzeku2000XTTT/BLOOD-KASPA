#!/usr/bin/env python3
"""Reproduce exact typechecked private staged inputs, no engine invocation."""
from pathlib import Path
import hashlib,json,sys
h=Path(__file__).resolve().parent
prior,out=map(Path,sys.argv[1:])
base=json.loads((h/'BASE-STAGED-SHA256.json').read_text())
final=json.loads((h/'FINAL-STAGED-SHA256.json').read_text())
sha=lambda x:hashlib.sha256(x).hexdigest()
assert len(base)==198 and len(final)==204
assert all(sha((prior/n).read_bytes())==v for n,v in base.items())
out.mkdir(parents=True,exist_ok=False)
for n,w in final.items():
 src=(h/'overlay'/n) if n not in base or base[n]!=w else (prior/n)
 data=src.read_bytes();assert sha(data)==w,n
 p=out/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
print('Exact checked stage inventory: 204 source files, 70 members')
