#!/usr/bin/env python3
from pathlib import Path
import argparse,json
def tape(candidate,active,joint,state,checkpoint,rev,active_mode,queries):
 pins=[bytes.fromhex(x)for x in (candidate,active,joint,state,checkpoint)]
 assert all(len(x)==32 and any(x)for x in pins)and 0<=rev<=2 and 1<=len(queries)<=32
 q=b'KBDJQR01'+b''.join(pins)+bytes([0 if active_mode else 1,rev])+len(queries).to_bytes(2,'little');total=0
 for x in queries:
  if x[0]=='status':q+=b'\x01'
  elif x[0]=='height':q+=b'\x02'+x[1].to_bytes(8,'little')
  elif x[0]=='id':z=bytes.fromhex(x[1]);assert len(z)==32;q+=b'\x03'+z
  elif x[0]=='lookup':z=bytes.fromhex(x[1]);assert len(z)==32;q+=b'\x05'+z+x[2].to_bytes(4,'little')
  elif x[0]in ('chainPage','utxoPage'):
   lim=x[2];assert 1<=lim<=128;total+=lim;q+=bytes([4 if x[0]=='chainPage'else 6])+x[1].to_bytes(8,'little')+lim.to_bytes(2,'little')
  else:raise ValueError(x)
 assert len(q)<=4096 and total<=1024;return q
if __name__=='__main__':
 a=argparse.ArgumentParser()
 for n in ('candidate','active','joint','state','checkpoint'):a.add_argument('--'+n,required=True)
 a.add_argument('--revision',type=int,required=True);a.add_argument('--historical',action='store_true');a.add_argument('--queries',type=Path,required=True);a.add_argument('--out',type=Path,required=True);o=a.parse_args();o.out.write_bytes(tape(o.candidate,o.active,o.joint,o.state,o.checkpoint,o.revision,not o.historical,json.loads(o.queries.read_text())))
