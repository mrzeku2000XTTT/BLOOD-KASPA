from pathlib import Path
import json,hashlib,argparse
H=Path(__file__).resolve().parent
h=lambda b:hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser()
    pins=json.loads((H/'OWNERS.json').read_text())
    p.add_argument('profile',choices=tuple(pins))
    p.add_argument('prior',type=Path)
    p.add_argument('destination',type=Path)
    p.add_argument('--with-prior-num2bin',action='store_true')
    a=p.parse_args();row=pins[a.profile]
    raw=a.prior.read_bytes()
    if h(raw)!=row['prior_with_NUM2BIN' if a.with_prior_num2bin else 'prior_exact']:raise ValueError('wrong prior owner')
    for old,new in json.loads((H/'SPLICES.json').read_text()):
        old,new=old.encode(),new.encode()
        if raw.count(old)!=1:raise ValueError('ambiguous splice')
        raw=raw.replace(old,new,1)
    if h(raw)!=row['combined_with_NUM2BIN' if a.with_prior_num2bin else 'only_this_patch']:raise ValueError('wrong result')
    with a.destination.open('xb')as f:f.write(raw)
if __name__=='__main__':main()
