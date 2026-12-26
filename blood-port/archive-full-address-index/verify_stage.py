#!/usr/bin/env python3
from pathlib import Path
import hashlib,sys
H=Path(__file__).resolve().parent
root=Path(sys.argv[1]);mode=sys.argv[2];assert mode in ('VM','NATIVE')
files=sorted(x for x in root.rglob('*')if x.is_file()and '.blood' not in x.relative_to(root).parts and(x.suffix=='.blood'or x.name=='LICENSE'))
actual=''.join(f'{hashlib.sha256(x.read_bytes()).hexdigest()}  {x.relative_to(root)}\n'for x in files)
assert actual==(H/f'STAGED-{mode}-SHA256.txt').read_text()
print(f'Exact {mode} staged Blood source hashes: {len(files)}')
