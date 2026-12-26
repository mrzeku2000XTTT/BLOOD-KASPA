#!/usr/bin/env python3
from pathlib import Path
import argparse,json,hashlib
H=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
class Reader:
 def __init__(self,b):self.b=b;self.i=0
 def take(self,n):assert self.i+n<=len(self.b);s=self.b[self.i:self.i+n];self.i+=n;return s
 def n(self):return int.from_bytes(self.take(8),'little')
 def ns(self,n):return [self.n()for _ in range(n)]
 def lst(self):return self.ns(self.n())
def compare(path,write):
 f=json.loads((H/'FIXTURES.json').read_text());ops=f['ops'];b=Reader(path.read_bytes());assert b.take(8)==b'KBSWCOUT' and b.n()==len(ops)
 for x in ops:
  op,row,k,old,c0,c1=b.ns(6);assert [op,row,k,old,c0,c1]==[x['op'],x['row'],x['kind'],x['old'],*x['counts']]
  q=x['report']
  expect=[[],[]]
  if op<=1:
   numeric,reused=b.ns(2);rs=b.lst();nd=b.lst();assert numeric==q['numeric'] and reused==q['reused'] and rs==q['rows'] and nd==(sorted(q['non'])if k==0 else []),(op,row,k,q,numeric,reused,rs,nd)
   expect[k]=q['probes']
  elif op==2:assert b.n()==q['existed']
  elif op==3:assert b.n()==q['value'];expect[1]=q['probes']
  else:assert b.lst()==q['done'];expect=q['probes']
  got=[b.lst(),b.lst()];assert got==expect,(op,row,k,got,expect)
 assert b.i==len(b.b)
 x=dict(original_cases=len(ops),archive_rows=f['source_rows'],source_pin=f['source_pin'],output_sha256=sha(b.b),direct_arc_reuses=sum(q['report'].get('reused',0)for q in ops),intermediate_hits=sum(q['report'].get('stop')==5 for q in ops),no_state_or_current_authority=True)
 s=json.dumps(x,sort_keys=True,indent=2)+'\n'
 if write:(H/'RUST-REFERENCE.json').write_text(s)
 else:assert s==(H/'RUST-REFERENCE.json').read_text()
 print('exact original',x)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--output',type=Path,required=True);a.add_argument('--write',action='store_true');x=a.parse_args();compare(x.output,x.write)
