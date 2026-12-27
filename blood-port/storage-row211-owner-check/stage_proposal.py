#!/usr/bin/env python3
"""Check prior source pins, then optionally write exactly two proposed files into a new overlay directory."""
from pathlib import Path
import argparse,hashlib,json
p=argparse.ArgumentParser();p.add_argument('prior_stage',type=Path);p.add_argument('prior_package',type=Path);p.add_argument('--overlay-out',type=Path);a=p.parse_args()
H=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
l=(a.prior_package/'STAGED-SHA256.txt').read_text().splitlines();assert len(l)==51
for line in l:
 z,n=line.split('  ');assert sha((a.prior_stage/n).read_bytes())==z,n
e=(a.prior_stage/'app/entry.blood').read_text()
assert sha(e.encode())=='429166a385acff30c61a9ae42956966c7a57d7c038f01a347c6f361e7a281ddb'
q=' if cmd=="store-view"{';assert e.count(q)==1
files={'app/entry.blood':e.replace(q,(H/'entry.part').read_text()+q),'app/parent_view.blood':(H/'parent_view.blood').read_text()}
if a.overlay_out:
 a.overlay_out.mkdir(mode=0o700,parents=False,exist_ok=False);(a.overlay_out/'app').mkdir()
 for n,s in files.items():(a.overlay_out/n).write_text(s)
print(json.dumps({k:sha(s.encode())for k,s in files.items()},sort_keys=True))
