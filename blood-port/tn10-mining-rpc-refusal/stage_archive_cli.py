#!/usr/bin/env python3
"""Separate offline CLI only, stage exact previous archive proof source."""
import argparse,hashlib,subprocess,sys,shutil,os
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;A=P/'archive-mining-template-review'
sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(A/'stage_workspace.py')=='a6568e5c381d2bb9d72b7b06a42d4ee3f69aa63d20fb461fed0976939e8d8563'
assert sha(A/'fixture-manifest.json')=='32160620c39efa0b2268c885b81dd6469a0f039c665a492104360262fd99ccc9'
assert sha(A/'template.blood')=='57c646db36cb3fb84c2e8f8ca06096aa5e24d45cd862cd3b1446cdff2d004510'
r=subprocess.run([sys.executable,str(A/'stage_workspace.py')],check=True,capture_output=True,text=True)
print(r.stdout,end='');print(r.stderr,end='',file=sys.stderr)
line=next(x for x in r.stdout.splitlines()if x.startswith('Template review source-only test workspace: '))
ws=Path(line.split(': ',1)[1]);assert ws.is_dir()
d=ws/'archive-cli';d.mkdir()
for n in ('package.blood','entry.blood'):shutil.copyfile(H/'archive-cli'/n,d/n)
w=ws/'workspace.blood';s=w.read_text();assert s.count('"template"]')==1;w.write_text(s.replace('"template"]','"template","archive-cli"]'))
print('Archive CLI source-only workspace: '+str(ws))
