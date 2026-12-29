from pathlib import Path
import json,hashlib,argparse
H=Path(__file__).resolve().parent
sha=lambda x:hashlib.sha256(x).hexdigest()
def main():
    p=argparse.ArgumentParser(description='Derive selected source overlays from exact prior source stage; never build or run.')
    p.add_argument('prior_source_stage',type=Path);p.add_argument('destination',type=Path)
    p.add_argument('--native-layout',action='store_true')
    a=p.parse_args();mode='NATIVE' if a.native_layout else 'PURE'
    old={n:h for h,n in (line.split('  ',1)for line in (H/f'PRIOR-{mode}-STAGE-SOURCE-SHA256.txt').read_text().splitlines())}
    new={n:h for h,n in (line.split('  ',1)for line in (H/f'PROPOSED-{mode}-STAGE-SOURCE-SHA256.txt').read_text().splitlines())}
    if set(p.relative_to(a.prior_source_stage).as_posix()for p in a.prior_source_stage.rglob('*')if p.is_file())!=set(old):raise ValueError('wrong source roster')
    for n,w in old.items():
        p=a.prior_source_stage/n
        if p.is_symlink() or sha(p.read_bytes())!=w:raise ValueError('wrong prior source: '+n)
    out={}
    for n,e in json.loads((H/'STAGE-EDITS.json').read_text()).items():
        b=(a.prior_source_stage/n).read_bytes();x,y=e['before'].encode(),e['after'].encode()
        if sha(b)!=e['old_sha256'] or b.count(x)!=1:raise ValueError('wrong source')
        c=b.replace(x,y,1)
        if sha(c)!=new[n] or c.replace(y,x,1)!=b:raise ValueError('wrong successor')
        out[n]=c
    test=(H/'zero_accepted_order_tests.blood.part').read_bytes()
    n='acceptance/zero_accepted_order_tests.blood'
    if sha(test)!=new[n] or n in old:raise ValueError('wrong new test')
    out[n]=test
    a.destination.mkdir(exist_ok=False)
    for n,b in sorted(out.items()):
        p=a.destination/n;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb')as f:f.write(b)
if __name__=='__main__':main()
