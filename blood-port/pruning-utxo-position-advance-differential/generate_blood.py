#!/usr/bin/env python3
import json,hashlib,argparse
from pathlib import Path
H=Path(__file__).resolve().parent
def generate():
 f=json.loads((H/'FIXTURES.json').read_text());r=f['roots'][0]
 def b(x):return 'pphex(b"'+x+'")'
 # Rust compares exact every resulting row/state/physical/root/ops.
 trace=b'KBPPRO01'+len(f['edges']).to_bytes(8,'little')+b''.join(x['child'].to_bytes(8,'little')+bytes.fromhex(x['state']+x['physical']+x['after'])+x['operations'].to_bytes(8,'little')for x in f['edges'])
 text='namespace kaspa.archive_relative_anchor\npriv fn pphex(v:[u8])->Vec<u8>{let out:Vec<u8>=[];for j in 0..v.len()/2{let a=v[2*j];let b=v[2*j+1];out.push((if a<=57{a-48}else{a-87})*16+(if b<=57{b-48}else{b-87}))};out}\n'
 text+=f'priv fn position_corpus_pin()->Vec<u8>{{{b(f["wire_sha256"])}}}\npriv fn position_base()->(Vec<u8>,Vec<u8>){{({b(r["state"])},{b(r["physical"])})}}\n'
 text+=f'priv fn position_trace_pin()->Vec<u8>{{{b(hashlib.sha256(trace).hexdigest())}}}\n'
 for n in [402,602]:
  r=next(x for x in f['roots']if x['row']==n);text+=f'priv fn position_expected_{n}()->(Vec<u8>,Vec<u8>,u64){{({b(r["root"])},{b(r["physical"])},{r["count"]})}}\n'
 return text
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');x=a.parse_args();p=H/'gold.blood';d=generate()
 if x.check:assert p.read_text()==d
 else:p.write_text(d)
 print('gold',hashlib.sha256(d.encode()).hexdigest())
