from pathlib import Path
import argparse,json,hashlib
H=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser(description='Derive exact corrected CC covenant source from prior checked i32 successor; no stage/run')
    p.add_argument('prior',type=Path);p.add_argument('destination',type=Path);a=p.parse_args()
    e=json.loads((H/'SPLICES.json').read_text());b=a.prior.read_bytes()
    if sha(b)!=e['prior_sha256']:raise ValueError('wrong prior successor')
    for x,y in e['splices']:
        x,y=x.encode(),y.encode()
        if b.count(x)!=1:raise ValueError('unexpected source')
        b=b.replace(x,y,1)
    if sha(b)!=e['new_sha256']:raise ValueError('unexpected new source')
    test=(H/'cc_mixed_invalid_tests.blood.part').read_bytes()
    if sha(test)!=e['test_sha256']:raise ValueError('unexpected test')
    a.destination.mkdir(exist_ok=False)
    for n,raw in [('covenant.blood',b),('cc_mixed_invalid_tests.blood',test)]:
        with (a.destination/n).open('xb')as f:f.write(raw)
if __name__=='__main__':main()
