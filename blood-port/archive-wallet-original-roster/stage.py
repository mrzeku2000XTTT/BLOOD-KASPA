#!/usr/bin/env python3
"""Restage exactly the tested existing-rooted-owner source inventory."""
import hashlib,json,sys
from pathlib import Path
h=Path(__file__).resolve().parent;prior,out=map(Path,sys.argv[1:])
sha=lambda b:hashlib.sha256(b).hexdigest()
base=json.loads((h/'BASE-STAGED-SHA256.json').read_text())
final=json.loads((h/'FINAL-STAGED-SHA256.json').read_text())
assert len(base)==191 and len(final)==198
assert all(sha((prior/n).read_bytes())==w for n,w in base.items())
out.mkdir(parents=True,exist_ok=False)
for n,w in final.items():
 src=(h/'overlay'/n) if n not in base or base[n]!=w else (prior/n)
 data=src.read_bytes();assert sha(data)==w,n
 p=out/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
print('Exact tested source inventory:',len(final),'files')
