#!/usr/bin/env python3
"""Exact previous single-stream pure proof/state sources; add read-only API."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-single-stream-ibd-state';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def stage(root,record=False):
    assert sha(OLD/'stage.py')=='6457819a77b1ae54415a15ff4c228d1302c7df308d4f859bea0a70e6d6307dff'
    assert sha(OLD/'STAGED-SHA256.txt')=='5ec4650427e65c33b22bd7c4462a58e5059672deb5f158f0548b583f0746edf3'
    for line in (H/'SOURCE-SHA256.txt').read_text().splitlines():
        pin,rel=line.split('  ');assert sha(P/rel)==pin,rel
    spec=importlib.util.spec_from_file_location('prior_archive_reader_stage',OLD/'stage.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.stage(root)
    shutil.copyfile(H/'storage_reader.blood',root/'shards'/'archive_reader.blood')
    shutil.copyfile(H/'reader_gate.blood',root/'complete'/'archive_reader.blood')
    a=root/'reader-cli';a.mkdir()
    for f in ('package.blood','query.blood','tests.blood'):shutil.copyfile(H/'app'/f,a/f)
    w=root/'workspace.blood';members=json.loads(w.read_text().split('members:',1)[1].split(',toolchain:',1)[0]);members.append('reader-cli')
    w.write_text('Workspace {members: '+json.dumps(members)+',toolchain:"0.0.22"}\n')
    text=''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*.blood'))if '.blood' not in p.relative_to(root).parts)
    ledger=H/'STAGED-SHA256.txt'
    if record:ledger.write_text(text)
    else:assert text==ledger.read_text()
    print('exact prior single-stream archive proof + typed read-only reader:',len(text.splitlines()),'source files',flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--record',action='store_true');a=p.parse_args();a.stage.mkdir(parents=True);stage(a.stage,a.record)
