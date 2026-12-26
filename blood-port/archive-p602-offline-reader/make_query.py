#!/usr/bin/env python3
"""Encode explicit bounded archive-only query tapes."""
from pathlib import Path
import argparse,json
H=Path(__file__).resolve().parent;P=H.parent
def tape(active,pin,checkpoint,rev,active_mode,queries):
 fields=[bytes.fromhex(x)for x in (active,pin,checkpoint)];assert all(len(x)==32 and any(x)for x in fields)
 assert 0<=rev<=2 and 1<=len(queries)<=32
 q=b'KBP6QR01'+b''.join(fields)+bytes([0 if active_mode else 1,rev])+len(queries).to_bytes(2,'little')
 total=0
 for x in queries:
  if x[0]=='status':q+=b'\x01'
  elif x[0]=='lookup':
   id=bytes.fromhex(x[1]);assert len(id)==32 and 0<=x[2]<2**32
   q+=b'\x02'+id+x[2].to_bytes(4,'little')
  elif x[0]=='page':
   assert 0<=x[1]<2**64 and 1<=x[2]<=128
   q+=b'\x03'+x[1].to_bytes(8,'little')+x[2].to_bytes(2,'little');total+=x[2]
  else:raise ValueError(x)
 assert len(q)<=2048 and total<=1024
 return q
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--active-pin',required=True);p.add_argument('--generation',required=True);p.add_argument('--checkpoint',required=True);p.add_argument('--revision',type=int,required=True);p.add_argument('--historical',action='store_true');p.add_argument('--queries',type=Path,required=True,help='JSON query vectors [["status"],["lookup",id_hex,index],["page",offset,limit]]');p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.write_bytes(tape(a.active_pin,a.generation,a.checkpoint,a.revision,not a.historical,json.loads(a.queries.read_text())))
