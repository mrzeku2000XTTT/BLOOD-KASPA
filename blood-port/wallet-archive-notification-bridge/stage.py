#!/usr/bin/env python3
from pathlib import Path
import hashlib,subprocess,sys,shutil
h=Path(__file__).resolve().parent
repo,rust,reducer,out=map(Path,sys.argv[1:])
pins={'stage.py':'6a8f6a800da7b24b08fcb2e936822d0a296fbfd51daeb94db53294719a1d8e98','reducer/reducer.blood':'714b11ca01597185e1ed4faad877a1675cb2d0e4964958048f98311f0c4f3f1a','reducer/package.blood':'ad0650b8aa17c6eae555359dc7f03d926fbcf1f3cbdb510491907c6bf7ba3c67','SHA256SUMS':'8e5fffa719f9daa5271e336896f441c748ee209fc929351726122959caf393eb'}
for n,w in pins.items():
 b=(reducer/n).read_bytes();assert hashlib.sha256(b).hexdigest()==w,n
 print(w,n,flush=True)
subprocess.run([sys.executable,str(reducer/'stage.py'),str(repo),str(rust),str(out)],check=True)
shutil.copytree(h/'bridge',out/'bridge')
p=out/'workspace.blood';s=p.read_text();assert s.count('"reducer"')==1;p.write_text(s.replace('"reducer"','"reducer","bridge"'))
