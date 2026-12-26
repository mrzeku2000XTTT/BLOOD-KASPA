#!/usr/bin/env python3
from pathlib import Path
import hashlib,re,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent
def read(p,h):
 b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==h,p;return b
def stage(root):
 root.mkdir(parents=True,exist_ok=True);a=root/'addr';w=root/'hd';a.mkdir();w.mkdir()
 for name,h in [('address.blood','5220f39990d86a9534267469d9153c96c230b58088f790c5b3f219c9875be8d9'),('package.blood','ef286b16ed7eafea7aaaa7647835c9cc98e502760aaa07a907c4428fc0ac3695')]:
  (a/name).write_bytes(read(P/'core-workspace/address'/name,h))
 source=read(P/'signature-verification/verify.blood','0269dcea485d26c4512999e88d417b65c8628f70bf4f895c78739249837fca38').decode()
 first=source.index('struct Point');last=source.index('fn challenge(')
 group=source[first:last]
 group=re.sub(r'^fn ','priv fn ',group,flags=re.M);group=re.sub(r'^struct ','priv struct ',group,flags=re.M)
 assert 'verify_schnorr'not in group and 'verify_ecdsa'not in group
 (w/'public_group.blood').write_text('namespace kaspa.wallet_hd_public\n'+group)
 for f in ('package.blood','hd.blood','fingerprint.blood','entry.blood','tests.blood'):
  shutil.copyfile(H/f,w/f)
 (root/'workspace.blood').write_text('Workspace {members:["addr","hd"],toolchain:"0.0.22"}\n')
 files=sorted(x for x in root.rglob('*')if x.is_file()and '.blood'not in x.relative_to(root).parts and x.suffix=='.blood')
 s=''.join(f'{hashlib.sha256(x.read_bytes()).hexdigest()}  {x.relative_to(root)}\n'for x in files)
 if (H/'STAGED-SHA256.txt').exists():assert s==(H/'STAGED-SHA256.txt').read_text()
 if '--write-pins'in sys.argv:(H/'STAGED-SHA256.txt').write_text(s)
 print('Exact prior public secp256k1 group/address and new watch-only HD sources:',len(files))
if __name__=='__main__':stage(Path(sys.argv[1]))
