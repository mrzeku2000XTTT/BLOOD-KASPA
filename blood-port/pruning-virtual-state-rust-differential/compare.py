#!/usr/bin/env python3
from pathlib import Path
import argparse,json,hashlib
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest()
def compare(stage):
 d=json.loads((H/'FIXTURES.json').read_text());assert sha((stage/'virtual.txt').read_bytes())==d['virtual_input_sha256']
 expected=[]
 for c in d['cases']:
  r=c['row'];expected.append(f"ACTUAL {r} {c['daa']} {c['bits']} {c['pmt']} {c['before_count']} {c['after_count']} {len(c['add'])} {len(c['remove'])} {c['after_root']} {c['sequence']}")
  expected += [f"CONTROL {r} DaaWindow after partial before virtual",f"CONTROL {r} MedianWindow after partial before virtual",f"CONTROL {r} virtual db failure panics, partial retained/model virtual unchanged"]
  if r==602:expected.append(f"CONTROL {r} missing own input refuses before partial")
 b=('\n'.join(expected)+'\n').encode();assert b==(stage/'output.txt').read_bytes();print('exact original virtual state and modeled partial/virtual failure controls',sha(b))
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);x=a.parse_args();compare(x.stage)
