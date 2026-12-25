#!/usr/bin/env python3
"""Absent-only bounded restoration of exact original archive header fixture."""
from pathlib import Path
import gzip,hashlib,base64,json,io,sys,os
H=Path(__file__).resolve().parent;C=H/'checkpoints';p=H/'archive-source.bin'
expect='27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2';size=1856474
sha=lambda b:hashlib.sha256(b).hexdigest()
assert not p.is_symlink()
if p.exists():
    assert p.is_file()and p.stat().st_size==size and sha(p.read_bytes())==expect
else:
    assert '--verify-only' not in sys.argv
    m=json.load(open(C/'manifest.json'));assert m['raw_bytes']==size and m['raw_sha256']==expect and len(m['chunks'])==2
    b=b''
    for i,e in enumerate(m['chunks']):
        assert e['file']==f'archive.{i:03}.b64'
        q=C/e['file'];assert not q.is_symlink() and q.is_file() and q.stat().st_size==e['bytes']<=400000
        v=q.read_bytes();assert sha(v)==e['sha256'];b+=v
    with gzip.GzipFile(fileobj=io.BytesIO(base64.b64decode(b,validate=True)),mode='rb')as f:
        raw=f.read(size+1)
    assert len(raw)==size and sha(raw)==expect
    with p.open('xb')as f:f.write(raw)
print('exact archive source bytes verified',size,expect)
