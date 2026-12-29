from pathlib import Path
import argparse, json, hashlib
H=Path(__file__).resolve().parent
h=lambda b:hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser(description='Derive exact three prospective source files; no stage/build/run.')
    p.add_argument('prior_covenant',type=Path)
    p.add_argument('prior_direct_tests',type=Path)
    p.add_argument('destination',type=Path)
    a=p.parse_args();edits=json.loads((H/'SPLICES.json').read_text())
    out={}
    for n,src in [('covenant.blood',a.prior_covenant),('direct_tests.blood',a.prior_direct_tests)]:
        e=edits[n];raw=src.read_bytes();old=e['before'].encode();new=e['after'].encode()
        if h(raw)!=e['before_sha256'] or raw.count(old)!=1:raise ValueError('unknown previous source')
        b=raw.replace(old,new,1)
        if h(b)!=e['after_sha256'] or b.replace(new,old,1)!=raw:raise ValueError('unexpected successor')
        out[n]=b
    b=(H/'checked_i32_tests.blood.part').read_bytes()
    meta=json.loads((H/'SOURCE-PINS.json').read_text())
    if h(b)!=meta['candidate_scope']['new_test_sha256']:raise ValueError('test bytes changed')
    out['checked_i32_tests.blood']=b
    a.destination.mkdir(exist_ok=False)
    for n,b in sorted(out.items()):
        with (a.destination/n).open('xb')as f:f.write(b)
if __name__=='__main__':main()
