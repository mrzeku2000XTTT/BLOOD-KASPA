#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,sys,subprocess,shutil
h=Path(__file__).resolve().parent;prior,rust,out=map(Path,sys.argv[1:])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert subprocess.check_output(['git','-C',str(rust),'rev-parse','HEAD']).decode().strip()=='2607c4629fe3eddad4e957247c6955358fc96e04'
pins=json.loads((h/'source-pins.json').read_text())
for p,w in pins['original_rust'].items():assert sha(rust/p)==w,p
for p,w in pins['codec_base'].items():assert sha(prior/p)==w,p
for p,w in pins['wallet_static_base'].items():assert sha(prior/p)==w,p
out.mkdir(parents=True,exist_ok=False)
for p,w in pins['codec_base'].items():
 f=out/p;f.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(prior/p,f)
for d in ('txcodec','body'):
 for p in (h/'proposed'/d).glob('*.blood'):shutil.copyfile(p,out/d/p.name)
subprocess.run([sys.executable,str(h/'generate_codec_vectors.py'),str(out/'body/archive_relay_vectors.blood'),str(out/'codec-vectors.json')],check=True)
assert sha(out/'body/archive_relay_vectors.blood')==sha(h/'proposed/body/archive_relay_vectors.blood')
assert sha(out/'codec-vectors.json')==sha(h/'codec-vectors.json')
(out/'workspace.blood').write_text('Workspace {members:["txcodec","body","merkle"],toolchain:"0.0.22"}\n')
print('Pinned codec-only inputs and regenerated independent v0 vectors match; no wallet owner build.')
