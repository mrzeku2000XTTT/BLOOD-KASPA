#!/usr/bin/env python3
"""Reproducible stage on a private *copy* so upstream fixture materialization is never in-place."""
import hashlib,shutil,subprocess,os,sys
from pathlib import Path
H=Path(__file__).resolve().parent
P=Path(sys.argv[1]).resolve();S=Path(sys.argv[2]).resolve()
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
assert not S.exists();S.mkdir(mode=0o700)
for l in (H/'UPSTREAM-SHA256.txt').read_text().splitlines():
 z,n=l.split('  ');assert sha(P/n)==z,n
Q=S/'source-copy';shutil.copytree(P,Q)
W=S/'workspace';W.mkdir()
# Use original pinned native proof/stores and actual committed source material.
old=Q/'archive-full-type-state'
script=(old/'run_tests.sh').read_text()
assert hashlib.sha256(script.encode()).hexdigest()=='0b1ac767fa6ecef5acd00aa9b0c123d2a750928d74c515aa1989dd1d44c06a80'
prefix=script[:script.index('export BLOOD_OFFLINE=')]
prefix=prefix[prefix.index('mkdir -p "$scratch/"'):]
subprocess.run(['bash','-euo','pipefail','-c',prefix],env=os.environ|{'ENGINE':'privacy','here':str(old),'scratch':str(W)},check=True)
prior=Q/'archive-full-selected-chain-map';subprocess.run([sys.executable,str(prior/'stage.py'),str(W)],check=True)
d=W/'archive-full-disk';shutil.copyfile(Q/'archive-joint-chain-reader'/'reader.blood',d/'active_reader.blood')
shutil.copyfile(H/'reconcile.blood',d/'reconcile.blood')
j=W/'joint'
s=(old/'joint-package.blood.entry').read_text()
s=s.replace('deps:[','deps:[Dep{name:"kaspa_archive_selected_oracle"},').replace('caps:[.Fs],test_caps:','caps:[.Fs,.Env,.Stdio],entry:"kaspa.full_archive_joint.main",test_caps:',1)
(j/'package.blood').write_text(s)
shutil.copyfile(prior/'fixture.blood',j/'fixture.blood')
for f in H.glob('*.driver'):shutil.copyfile(f,j/(f.name.removesuffix('.driver')+'.blood'))
q=W/'chain-oracle';q.mkdir()
for n in ('package.blood','expected.blood'):shutil.copyfile(Q/'archive-full-selected-chain-regression-oracle'/n,q/n)
f=W/'workspace.blood';f.write_text(f.read_text().replace('],toolchain:',',"joint","chain-oracle"],toolchain:'))
subprocess.run([sys.executable,str(prior/'generate_corpus.py'),'--emit',str(W/'original-source.bin')],check=True)
manifest=''.join(f'{sha(p)}  {p.relative_to(W)}\n' for p in sorted(W.rglob('*.blood')) if '.blood' not in p.relative_to(W).parts)
# Absolute generated fixture path is the only allowed workspace-variable source.
manifest=''.join(x+'\n'for x in manifest.splitlines()if not x.endswith('joint/fixture_path.blood'))
assert manifest==(H/'STAGED-SHA256.txt').read_text(),'staged source digest mismatch'
(S/'staged.sha256').write_text(manifest)
print('staged exact full typed reader, reconciler and archive fixture source count',len(manifest.splitlines()))
