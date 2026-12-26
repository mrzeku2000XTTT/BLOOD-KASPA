#!/usr/bin/env python3
"""Stage exact prior verified raw joint lab and add sealed reader + raw tests."""
from pathlib import Path
import argparse,hashlib,importlib.util,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-joint-physical-crash-lab';sys.dont_write_bytecode=True
sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
def stage(root,record=False):
    for line in (H/'SOURCE-SHA256.txt').read_text().splitlines():
        pin,rel=line.split('  ');assert sha(P/rel)==pin,rel
    spec=importlib.util.spec_from_file_location('raw_joint_stage',OLD/'stage.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.stage(root)
    d=root/'archive-full-disk'
    shutil.copyfile(H/'reader.blood',d/'active_chain_reader.blood');shutil.copyfile(H/'raw_reader_lab.blood',d/'raw_reader_lab.blood')
    p=d/'raw_physical_lab.blood';s=p.read_text();old="pub fn main()->u8{provide{std.sys.Host}{lab_run()}}";assert s.count(old)==1;p.write_text(s.replace(old,""))
    report=''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in sorted(root.rglob('*.blood'))if '.blood' not in x.relative_to(root).parts)
    if record:(H/'STAGED-SHA256.txt').write_text(report)
    else:assert report==(H/'STAGED-SHA256.txt').read_text()
    print('exact staged chain reader + raw-only lab',len(report.splitlines()),'sources',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--record',action='store_true');a=p.parse_args();a.stage.mkdir(parents=True);stage(a.stage.resolve(),a.record)
