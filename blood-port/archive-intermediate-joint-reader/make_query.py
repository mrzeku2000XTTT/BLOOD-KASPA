#!/usr/bin/env python3
"""Pack bounded read-only scope4 joint archive query tape."""
from pathlib import Path
import argparse,struct

def pack(proof,active,joint,state,mode,rev,queries):
 pins=[bytes.fromhex(x) if isinstance(x,str)else x for x in(proof,active,joint,state)]
 assert all(len(x)==32 and any(x)for x in pins)and mode in ('active','historical')and 0<=rev<=4 and 1<=len(queries)<=32
 out=b'KBJQR001'+b''.join(pins)+bytes([mode=='historical',rev])+struct.pack('<H',len(queries));pages=0
 for q in queries:
  if q[0]=='status':out+=b'\1'
  elif q[0]=='height':out+=b'\2'+struct.pack('<Q',q[1])
  elif q[0]=='id':
   x=bytes.fromhex(q[1]);assert len(x)==32;out+=b'\3'+x
  elif q[0]=='page':
   assert 1<=q[2]<=128;pages+=q[2];assert pages<=1024;out+=b'\4'+struct.pack('<QH',q[1],q[2])
  else:raise ValueError(q)
 assert len(out)<=2048;return out
if __name__=='__main__':
 a=argparse.ArgumentParser()
 for n in ('proof','active','joint','state','mode'):a.add_argument('--'+n,required=True)
 a.add_argument('--rev',required=True,type=int);a.add_argument('--status',action='store_true');a.add_argument('--height',type=int,action='append',default=[]);a.add_argument('--id',action='append',default=[]);a.add_argument('--page',action='append',default=[]);a.add_argument('--out',type=Path,required=True);q=a.parse_args()
 queries=([('status',)]if q.status else[])+[('height',n)for n in q.height]+[('id',i)for i in q.id]+[('page',*map(int,x.split(':')))for x in q.page]
 q.out.write_bytes(pack(q.proof,q.active,q.joint,q.state,q.mode,q.rev,queries))
