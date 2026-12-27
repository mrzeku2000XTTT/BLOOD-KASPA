#!/usr/bin/env python3
"""Prepare a new private offline, checksum-verified source-only scratch.
No downloads, no existing files overwritten.
"""
from pathlib import Path
import sys,hashlib,tarfile,subprocess
H=Path(__file__).resolve().parent
SRC,ARCH,GD,LAYOUT,CRATES,W=map(lambda a:Path(a).resolve(),sys.argv[1:7])
h=lambda x:hashlib.sha256(x).hexdigest()
assert subprocess.check_output(['git','-C',SRC,'rev-parse','HEAD'],text=True).strip()=='2607c4629fe3eddad4e957247c6955358fc96e04'
for l in (H/'ORIGINAL-SOURCES-SHA256.txt').read_text().splitlines():
 z,n=l.split('  ');assert h((SRC/n).read_bytes())==z,n
W.mkdir(mode=0o700);(W/'src').mkdir();(W/'build').mkdir()
for l in (H/'CRATES-SHA256.txt').read_text().splitlines():
 z,n=l.split('  ');f=CRATES/n;assert f.is_file()and h(f.read_bytes())==z
 with tarfile.open(f)as t:
  for m in t.getmembers():
   assert m.name.split('/')[0]==n.removesuffix('.crate') and not any(x in ('..','')for x in m.name.split('/')) and (m.isfile()or m.isdir()),m.name
  t.extractall(W/'src',filter='data')
a=subprocess.check_output([sys.executable,str(H/'generate_adapter.py'),str(SRC),str(ARCH),str(GD),str(LAYOUT)])
assert h(a)=='939f60ec8db9efe4caed84686c6bccc19d194c492aba5fc449920a05b6eaa6a2'
(W/'adapter.rs').write_bytes(a)
print('8 exact crates, 14 exact Rust source files, immutable archive, exact original source-extracted adapter.')
