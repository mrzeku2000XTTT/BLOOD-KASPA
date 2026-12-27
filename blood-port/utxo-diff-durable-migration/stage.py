#!/usr/bin/env python3
"""Stage pinned production components; never open/write the source checkout or a preexisting database for writing."""
from pathlib import Path
import sys, shutil, hashlib
H=Path(__file__).resolve().parent
P=Path(sys.argv[1]).resolve(); S=Path(sys.argv[2]).resolve()
assert not S.exists(), S
for line in (H/'UPSTREAM-SHA256.txt').read_text().splitlines():
 z,n=line.split('  ');assert hashlib.sha256((P/n).read_bytes()).hexdigest()==z,n
members=['storage-value','versioned-store-keys','utxo-diff-value','utxo-diff-versioned-batch','utxo-persistence','storage-journal','app']
S.mkdir(mode=0o700)
for k in members:
 q=S/k;q.mkdir();src=H if k=='app' else P/k
 for f in src.glob('*.blood'):
  shutil.copyfile(f,q/f.name)
# The journal retains its exact on-disk frame, checked redo, recovery and sync code.
# Give this diagnostic application its own checkpoint magic and opt into exact
# outer diff-key shapes. Unknown one-byte suffixes remain opaque, never migrated.
f=S/'utxo-persistence/codec.blood';s=f.read_text()
assert s.count('if key[0] == 27 {')==1 and s.count('KBP10DB!')==2
f.write_text(s.replace('KBP10DB!','KBDIFDB1').replace('if key[0] == 27 {','if key[0] == 25 { return key.len() == 33 || key.len() == 34 }\n    if key[0] == 27 {')+'\n'+(H/'schema.blood.part').read_text())
(S/'workspace.blood').write_text('Workspace{members:['+','.join('"'+k+'"'for k in members)+'],toolchain:"0.0.22"}\n')
if len(sys.argv)>3:
 assert sys.argv[3:]==['--crash-probe']
 p=S/'storage-journal/disk.blood';s=p.read_text();n='std.sys.Fs.sync(fd,std.os.SyncMode.Stable)?'
 assert s.count(n)==1
 p.write_text(s.replace(n,n+'\n'+(H/'barrier.blood.part').read_text()))
