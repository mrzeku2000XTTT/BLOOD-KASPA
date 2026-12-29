from pathlib import Path
import argparse, hashlib, json
here=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser(description='Derive a new file from an exact prior Blood owner; never update an existing file.')
    p.add_argument('owner',choices=tuple(json.loads((here/'OWNERS.json').read_text())))
    p.add_argument('prior',type=Path);p.add_argument('destination',type=Path);a=p.parse_args()
    row=json.loads((here/'OWNERS.json').read_text())[a.owner]
    raw=a.prior.read_bytes();old=(here/'before.blood.txt').read_bytes();new=(here/'after.blood.txt').read_bytes()
    if sha(raw)!=row['previous_sha256'] or raw.count(old)!=1:raise ValueError('unknown prior owner; refusing substitution')
    data=raw.replace(old,new,1)
    if sha(data)!=row['proposed_sha256']:raise ValueError('proposed owner digest mismatch')
    with a.destination.open('xb') as f:f.write(data)
if __name__=='__main__':main()
