#!/usr/bin/env python3
"""Construct only the original archival three-generation query tape.
This does not provide source proof or run the native verifier."""
from pathlib import Path
import argparse,json,sys
sys.dont_write_bytecode=True
from verify import tape
H=Path(__file__).resolve().parent
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--revision',type=int,choices=range(3),required=True);p.add_argument('--active',type=int,choices=range(3),required=True);p.add_argument('--historical',action='store_true');p.add_argument('--query',action='append',required=True,help='status, id:HEX, full:HEX, page:OFFSET:COUNT');p.add_argument('--out',type=Path,required=True);o=p.parse_args()
 d=json.loads((H/'oracle.json').read_text());r=d['reports'];assert o.revision<=o.active and (o.historical or o.revision==o.active)
 assert 1<=len(o.query)<=32;qs=[];pages=bodies=0
 for s in o.query:
  a=s.split(':');t=a[0]
  if t=='status':assert len(a)==1;qs.append((t,))
  elif t in ('id','full'):
   assert len(a)==2 and len(bytes.fromhex(a[1]))==32 and a[1]==bytes.fromhex(a[1]).hex();qs.append((t,a[1]));bodies+=t=='full'
  elif t=='page':
   assert len(a)==3;off,n=map(int,a[1:]);assert 0<=off<=321 and 1<=n<=128;pages+=n;qs.append((t,off,n))
  else:raise AssertionError('unsupported query')
 assert pages<=1024 and bodies<=4
 o.out.write_bytes(tape(r[o.revision],r[o.active]['jointGeneration'],not o.historical,qs))
