#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,json
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest()
def compare(o):
 f=json.loads((H/'FIXTURES.json').read_text());assert sha((o/'commit-input.txt').read_bytes())==f['input_sha256']
 lines=[]
 for r in f['routes']:
  x,y=r['from_row'],r['to_row'];lines += [f"ACTUAL {x} -> {y} split {r['split']} remove_path {len(r['reverse'])} add_path {len(r['forward'])} remove_utxo {r['removed']} add_utxo {r['added']} operations {r['batch_ops']} physical {r['after']}",f"CONTROL {x} -> {y} failed atomic model DB old; cache and LKG attempted new"]
 lines.append('CONTROL original low-level incorrect non-tip suffix creates inconsistent inverse; caller authority mandatory')
 b=('\n'.join(lines)+'\n').encode();assert b==(o/'output.txt').read_bytes();print('seven exact original atomic batch physical maps/path and cache failure controls',sha(b))
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);x=a.parse_args();compare(x.stage)
