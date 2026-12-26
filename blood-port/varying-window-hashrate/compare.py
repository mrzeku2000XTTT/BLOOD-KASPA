#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,struct,argparse
H=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
class Reader:
 def __init__(self,b):self.b=b;self.i=0
 def take(self,n):assert self.i+n<=len(self.b);r=self.b[self.i:self.i+n];self.i+=n;return r
 def n(self):return int.from_bytes(self.take(8),'little')
 def ns(self,n):return [self.n()for _ in range(n)]
def compare(fixture,output,write):
 a=Reader(fixture.read_bytes());b=Reader(output.read_bytes());assert a.take(8)==b'KBVWBLD1' and b.take(8)==b'KBVWOUT1';assert a.n()==b.n()==2
 total=0;rates=[]
 for q in range(2):
  n=a.n();full=a.n();depth=a.n()
  for _ in range(n):a.take(56);a.ns(4);a.ns(a.n())
  count=a.n();assert count==b.n()
  for _ in range(count):
   x=a.ns(8);y=b.ns(8);A=a.ns(a.n());B=b.ns(b.n());assert x==y and A==B,(q,x,y,A[:2],B[:2])
   if x[3]==0:rates.append(x[7])
   total+=1
 direct=a.n();assert direct==b.n()
 for _ in range(direct):a.take(72);assert a.ns(2)==b.ns(2)
 assert b.ns(7)==[1,2,2,0,1,0,2];assert b.ns(b.n())==[1,2,3,4];assert b.ns(b.n())==list(range(1,10001));assert a.i==len(a.b) and b.i==len(b.b)
 r=dict(archive_window_cases=total,independent_extrema_cases=direct,rpc_cases=7,synthetic_varying_cases=2,raw_hashrate_results=rates,output_sha256=sha(b.b),input_sha256=sha(a.b),original_bodies='original uncached window, exact wide integer hashrate, original RPC guards with std adapters')
 data=json.dumps(r,sort_keys=True,indent=2)+'\n'
 if write:(H/'RUST-REFERENCE.json').write_text(data)
 else:assert data==(H/'RUST-REFERENCE.json').read_text()
 print('exact original Rust',total,'archive windows,',direct,'arithmetic controls, 7 RPC guards, 2 synthetic windows',r['output_sha256'])
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--fixture',type=Path,required=True);a.add_argument('--output',type=Path,required=True);a.add_argument('--write',action='store_true');x=a.parse_args();compare(x.fixture,x.output,x.write)
