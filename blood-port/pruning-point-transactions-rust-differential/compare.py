#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,json
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest()
def compare(o):
 a=json.loads((H/'FIXTURES.json').read_text());assert sha((o/'input.txt').read_bytes())==a['input_sha256']
 expected=[]
 for c in a['cases']:
  for q in c['ordinary']:
   r=q['spent'];expected.append(f"ACTUAL {c['row']} ordinal {q['ordinal']} fee {q['fee']} digest {q['digest']} previous {r['id']}:{r['index']} amount {r['value']} daa {r['daa']} coinbase {str(r['coinbase']).lower()}")
  expected += [f"ACTUAL {c['row']} root-bound rows {c['rows']} bodies {c['body_count']} partial marker and single virtual request",f"CONTROL {c['row']} virtual failure after partial marker"]
  if c['ordinary']:
   expected += ['CONTROL missing input refused before partial marker','CONTROL immature coinbase refused','CONTROL sequence lock refused','CONTROL spend too high refused','CONTROL wrong storage mass refused','CONTROL wrong signature refused','CONTROL invalid sighash type refused','CONTROL partial validated count must refuse whole point']
 expected='\n'.join(expected)+'\n'; b=(o/'output.txt').read_bytes();assert b==expected.encode()
 print('exact original independently expected public ordinary fee/digest/rows and event-control transcript',sha(b))
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);x=a.parse_args();compare(x.stage)
