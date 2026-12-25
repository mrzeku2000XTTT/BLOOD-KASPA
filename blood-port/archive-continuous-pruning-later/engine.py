#!/usr/bin/env python3
"""Stage the same previously verified engine from exact pinned source files.

Only explicit namespace/resource-bound changes and later endpoint root-rebind
points, plus a private adoption-neutral receipt function in advances.blood.
No prior source files are edited. Fail closed on mismatched prerequisite.
"""
from pathlib import Path
import hashlib,sys
H=Path(__file__).resolve().parent;P=H.parent/'archive-continuous-pruning-advance'
PINS={'package.blood': '118179f1f4ec4a5fdfbc2ba1631bbc3470cd6fa31615924f001a3edf6b381a9a', 'continuous.blood': 'bfbfd668b3dc983b2dc12b0a226f166dd544be082c1d11bf989b0b2c859c4c9e', 'context.blood': '4847f6cbde068e238eeca78be5ead1310ea12e83936f381a890a04165ba30c03', 'indexed.blood': '4fbf101c6bab8d09358b2d68561a6f938a296a01bb2aaf4741b8e56489dcbb90', 'transactions.blood': '16b0bede4d3df129bb16ccbbf913f4708c824ccc8b39f0a84d7f803f068462e4', 'coloring.blood': '4f6083a2f110623fbd8d7bc2d074a5bcd28105db66c5df437acda57f028240de', 'windows.blood': 'ea532af0c0475e7c373aba028ecf24ef569ecae01d55121a7be39dd7d74bdd00'}
def transformed():
    output={}
    for f,want in PINS.items():
        raw=(P/f).read_bytes();assert hashlib.sha256(raw).hexdigest()==want,(f,'prerequisite source mismatch')
        t=raw.decode().replace('kaspa_archive_continuous_pruning_advance','kaspa_archive_continuous_pruning_later').replace('kaspa.archive_advance','kaspa.archive_later_pruning').replace('kaspa.advance_','kaspa.laterprune_')
        if f=='coloring.blood':
            assert t.count('MAX_VERTICES:u64=658')==1;t=t.replace('MAX_VERTICES:u64=658','MAX_VERTICES:u64=1053')
        if f=='windows.blood':
            assert t.count('m.len()>658')==1;t=t.replace('m.len()>658','m.len()>1053')
        if f=='context.blood':
            assert t.count('source.len()>657')==1;t=t.replace('source.len()>657','source.len()>1052')
        if f=='continuous.blood':
            for old,new in [('source.len()!=657','source.len()!=1052'),('all.len()!=657','all.len()!=1052'),('321..658','321..1053'),('row>657','row>1052'),('row==645||row==657{','row==645||row==657||row==855||row==1052{')]:
                assert t.count(old)>=1,(old,f);t=t.replace(old,new)
        output[f]=t
    return output
def digests():return {f:hashlib.sha256(t.encode()).hexdigest()for f,t in transformed().items()}
if __name__=='__main__':
    assert len(sys.argv)==2
    d=Path(sys.argv[1]);assert d.is_dir()
    for f,t in transformed().items():
        target=d/f
        if target.exists():assert target.read_text()==t,(f,'refuse overwrite')
        else:target.write_text(t)
