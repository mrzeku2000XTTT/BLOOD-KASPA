"""Exact source-only overlay into a fresh directory; never runs any compiler."""
from pathlib import Path
import argparse,hashlib
D=Path(__file__).resolve().parent
H=lambda b:hashlib.sha256(b).hexdigest()
def load(p,want):
    b=p.read_bytes();assert H(b)==want
    return {n:h for h,n in (line.split('  ',1) for line in b.decode().splitlines())}
def read_tree(p):
    assert p.is_dir() and not p.is_symlink()
    out={}
    for f in p.rglob('*'):
        assert not f.is_symlink()
        if f.is_file():out[f.relative_to(p).as_posix()]=f.read_bytes()
    return out
def apply(base,dest):
    old=load(D/'BASE-STAGE-SHA256.txt','2df6b965de5f7b8b68fdc2ed7d7fd103ef1428eaa2d79a15d1c33ea9f2f9b280')
    new=load(D/'STAGE-SHA256.txt','c597fff15866ef728c79f418b3fdc30e72ee17d33c023f2dfa782b59a8635257')
    assert len(old)==len(new)==34 and set(old)==set(new)
    assert {n for n in old if old[n]!=new[n]}=={'pure/capture-guard/guard.blood','pure/capture-guard/guard_tests.blood'}
    b=read_tree(base)
    assert {n:H(v)for n,v in b.items()}==old
    b['pure/capture-guard/guard.blood']=(D/'library_guard.blood').read_bytes()
    b['pure/capture-guard/guard_tests.blood']=(D/'library_guard_tests.blood').read_bytes()
    assert {n:H(v)for n,v in b.items()}==new and sum(map(len,b.values()))==132596
    assert not dest.exists()
    dest.mkdir(mode=0o700)
    for n,v in b.items():
        d=dest/n;d.parent.mkdir(parents=True,exist_ok=True)
        with d.open('xb')as f:f.write(v)
    assert {n:H(v)for n,v in read_tree(dest).items()}==new
    assert {n:H(v)for n,v in read_tree(base).items()}==old
    print('exact source-only 34-file successor; no compiler/runtime or peer')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('base_stage',type=Path);p.add_argument('fresh_dest',type=Path)
    a=p.parse_args();apply(a.base_stage,a.fresh_dest)
