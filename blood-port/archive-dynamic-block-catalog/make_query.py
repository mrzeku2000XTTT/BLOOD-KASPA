#!/usr/bin/env python3
from pathlib import Path
import argparse,json
def tape(candidate,active,joint,state,checkpoint,catalog,rev,mode,queries):
 pins=[bytes.fromhex(x)for x in (candidate,active,joint,state,checkpoint,catalog)]
 assert all(len(x)==32 and any(x)for x in pins)and 0<=rev<=2 and 1<=len(queries)<=32
 b=b'KBDMQR01'+b''.join(pins)+bytes([0 if mode else 1,rev])+len(queries).to_bytes(2,'little');total=0
 for x in queries:
  if x[0]=='status':b+=b'\x01'
  elif x[0]=='id':q=bytes.fromhex(x[1]);assert len(q)==32;b+=b'\x02'+q
  elif x[0]=='height':b+=b'\x03'+x[1].to_bytes(8,'little')
  elif x[0]=='page':
   assert 1<=x[2]<=128;total+=x[2];b+=b'\x04'+x[1].to_bytes(8,'little')+x[2].to_bytes(2,'little')
  else:raise ValueError(x)
 assert len(b)<=2048 and total<=1024;return b
if __name__=='__main__':
 a=argparse.ArgumentParser()
 for x in ('candidate','active','joint','state','checkpoint','catalog'):a.add_argument('--'+x,required=True)
 a.add_argument('--revision',type=int,required=True);a.add_argument('--historical',action='store_true');a.add_argument('--queries',type=Path,required=True);a.add_argument('--out',type=Path,required=True);o=a.parse_args();o.out.write_bytes(tape(o.candidate,o.active,o.joint,o.state,o.checkpoint,o.catalog,o.revision,not o.historical,json.loads(o.queries.read_text())))
