#!/usr/bin/env python3
from pathlib import Path
import hashlib,shutil,argparse
H=Path(__file__).resolve().parent;P=H.parent
sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
def copy(src,dst,names):
 dst.mkdir()
 for n in names:shutil.copyfile(src/n,dst/n)
def stage(root,native=True):
 copy(P/'core-workspace/header',root/'header',['package.blood','header.blood','hash.blood','parse.blood'])
 assert (P/'pow-validation/header.blood').read_bytes()==(root/'header/header.blood').read_bytes()
 copy(P/'pow-validation',root/'pow',['pow.blood','target.blood'])
 (root/'pow/package.blood').write_text('Package{name:"kaspa_public_pow_validation",src:".",caps:[],deps:[Dep{name:"kaspa_header_parser"}]}\n')
 copy(P/'block-work',root/'work',['package.blood','work.blood'])
 g=root/'adapter';g.mkdir()
 S=P/'scalable-pruning-proof-context'
 for n,d in {'context.blood':'6cf53a389bfcdc191abd29260bd95497347b11d78da8689fa4b4a6063764158e','apply.blood':'73bcbf772d6981992e781701ee3002b29a70363d44100b987dc523f736919913','coloring.blood':'935754914b47713b25c3bcc37b37d3bb7cab563e50a2e59db4b161d8bc2304b8','current_fixture.blood':'1c8f1fe788349f395cef79d3d3ea0e08d096ed1bcaa4a1615b14cee11bf395e1'}.items():
  assert sha(S/n)==d;shutil.copyfile(S/n,g/n)
 shutil.copyfile(S/'package.blood',g/'package.blood')
 for n in ('depth.blood','controls.blood','expected.blood','native.blood'):shutil.copyfile(H/n,g/n)
 (root/'workspace.blood').write_text('Workspace {members:["header","pow","work","adapter"],toolchain:"0.0.22"}\n')
 if native:shutil.copyfile(S/'archive-source.bin',root/'archive-source.bin')
 text=''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in sorted(root.rglob('*.blood')))
 if (H/'STAGED-SHA256.txt').exists():assert text==(H/'STAGED-SHA256.txt').read_text()
 return text
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--record',action='store_true');a=p.parse_args();a.stage.mkdir(parents=True,exist_ok=True);text=stage(a.stage)
 if a.record:(H/'STAGED-SHA256.txt').write_text(text)
