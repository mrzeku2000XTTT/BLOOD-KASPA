#!/usr/bin/env python3
"""Stage frozen same-stream pruning and ordinary archive wire sources, no prior edits."""
from pathlib import Path
import hashlib,json,sys,shutil,runpy,argparse
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent;sys.dont_write_bytecode=True
B=P/'archive-pruning-bundle-loopback';I=P/'archive-ibd-witness-loopback';A=P/'archive-pruning-finality-authority'
sha=lambda b:hashlib.sha256(b).hexdigest()
def sources(write=False):
 for base in (B,I):
  for line in (base/'PACKAGE-SHA256.txt').read_text().splitlines():
   h,rel=line.split('  ');assert sha((base/rel).read_bytes())==h,rel
 # run prior proof/trust + ordinary exact source manifests independently
 v=runpy.run_path(str(B/'stage.py'),run_name='prior_bundle_stage');v['sources'](False)
 v=runpy.run_path(str(I/'verify.py'),run_name='prior_ordinary_stage');v['pinned'](False)
 files=[B/n for n in ('PACKAGE-SHA256.txt','SOURCE-SHA256.txt','STAGED-SHA256.txt','VERIFICATION.json','ACTUAL-PRUNING-BUNDLE.json','generate.py','stage.py')]
 files += [I/n for n in ('PACKAGE-SHA256.txt','SOURCE-SHA256.txt','STAGED-SHA256.txt','VERIFICATION.json','ACTUAL-ARCHIVE-IBD.json','generate.py','verify.py')]
 files += [A/n for n in ('authority.blood','source.blood','work.blood','header.blood','parse.blood','hash.blood','source-receipt.json')]
 s=''.join(f'{sha(p.read_bytes())}  {p.relative_to(U)}\n' for p in sorted(set(files)));f=D/'SOURCE-SHA256.txt'
 if write:f.write_text(s)
 else:assert f.read_text()==s,'source pin mismatch'
 print(len(s.splitlines()),'exact new source pins, verified prior full bundle and ordinary manifests',flush=True)
def stage(root,write=False):
 v=runpy.run_path(str(B/'stage.py'),run_name='frozen_bundle_stage');v['stage'](root,False)
 w=root/'workspace.blood';members=json.loads(w.read_text().split('members:',1)[1].split(',toolchain:',1)[0])
 for n in ('server','client'):members.remove(n);shutil.rmtree(root/n)
 (root/'common').rename(root/'bundle-common');members[members.index('common')]='bundle-common'
 # Add original archival header authority, deduplicate only exact byte-identical
 # header parser, hash, work, parser source already present in staged packages.
 hp=root/'ibd/deps/block-transport/deps/peer-header/deps/header-parser'
 for n in ('header.blood','hash.blood','parse.blood'):assert (A/n).read_bytes()==(hp/n).read_bytes()
 assert (A/'work.blood').read_bytes()==(root/'work/work.blood').read_bytes()
 d=root/'archive-authority';d.mkdir();members.append('archive-authority')
 for n in ('authority.blood','source.blood'):shutil.copyfile(A/n,d/n)
 (d/'package.blood').write_text('Package{name:"kaspa_archive_pruning_finality_authority",src:".",caps:[],deps:[Dep{name:"kaspa_header_parser"},Dep{name:"kaspa_block_work"}]}\n')
 shutil.copytree(I/'common',root/'ordinary-common');members.append('ordinary-common')
 for n in ('common','server','client'):shutil.copytree(D/n,root/n);members.append(n)
 w.write_text('Workspace {members:'+json.dumps(members)+',toolchain:"0.0.22"}\n')
 text=''.join(f'{sha(p.read_bytes())}  {p.relative_to(root)}\n' for p in sorted(root.rglob('*')) if p.is_file());f=D/'STAGED-SHA256.txt'
 if write:f.write_text(text)
 else:assert f.read_text()==text,'staged source mismatch'
 print(len(text.splitlines()),'exact staged file pins',flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage-only',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();sources(o.write_pins);o.stage_only.mkdir();stage(o.stage_only,o.write_pins)
