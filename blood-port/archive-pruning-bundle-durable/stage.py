#!/usr/bin/env python3
"""Exact prior native archival receiver, additive content-addressed durability."""
from pathlib import Path
import argparse,hashlib,json,runpy,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;N=P/'archive-pruning-bundle-loopback'
sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def stage(root,record=False):
    for line in (H/'SOURCE-SHA256.txt').read_text().splitlines():
        pin,rel=line.split('  ');assert sha(P/rel)==pin,rel
    prior=runpy.run_path(str(N/'stage.py'),run_name='archive_bundle_prior_stage')
    prior['sources'](False);prior['stage'](root,False)
    w=root/'workspace.blood';members=json.loads(w.read_text().split('members:',1)[1].split(',toolchain:',1)[0])
    # The previous independent peer implementation remains exact on disk.
    # No listener or server/client entry is staged into this offline CLI.
    for d in ('server','client'):
        members.remove(d);shutil.rmtree(root/d)
    for name,files,src in [('bundle-durable',['package.blood','codec.blood','codec_tests.blood','authority.blood','disk.blood'],H),
        ('bundle-durable-cli',['package.blood','cli.blood'],H/'app')]:
        p=root/name;p.mkdir();members.append(name)
        for f in files:shutil.copyfile(src/f,p/f)
    w.write_text('Workspace {members:'+json.dumps(members)+',toolchain:"0.0.22"}\n')
    m=''.join(f'{sha(f)}  {f.relative_to(root)}\n' for f in sorted(root.rglob('*'))if f.is_file() and '.blood' not in f.relative_to(root).parts)
    f=H/'STAGED-SHA256.txt'
    if record:f.write_text(m)
    else:assert f.read_text()==m,'durable staged source mismatch'
    print(len(m.splitlines()),'exact native pure receiver + durability staged file pins',flush=True)
    return m
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--record',action='store_true');a=p.parse_args();a.stage.mkdir(parents=True);stage(a.stage,a.record)
