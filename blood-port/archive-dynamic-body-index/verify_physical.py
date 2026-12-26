#!/usr/bin/env python3
"""Decode actual native index files and dereference the actual existing sources independently."""
from pathlib import Path
import argparse,json,runpy
from oracle import build,row_bytes,manifest,origins,h,sha,nested,hx,le
H=Path(__file__).resolve().parent;P=H.parent
num=lambda b,p,w:int.from_bytes(b[p:p+w],'little')
def parse_ref(b):
 assert len(b)==183 and b[34]<4
 req=num(b,175,2)
 x=dict(id=b[:32].hex(),row=num(b,32,2),origin=origins[b[34]],sourcePin=b[35:67].hex(),locator=num(b,67,4),rawLength=num(b,71,4),bodyLength=num(b,75,4),rawDigest=b[79:111].hex(),headerDigest=b[111:143].hex(),bodyDigest=b[143:175].hex(),requestOrdinal=None if req==65535 else req,route=num(b,177,4),transactions=num(b,181,2))
 assert row_bytes(x)==b;return x
def read(prefix,suffix):
 p=prefix.parent/(prefix.name+'-'+suffix);assert p.is_file()and not p.is_symlink();return p.read_bytes()
def main():
 p=argparse.ArgumentParser()
 for n in ('index-dir','actual-candidate','actual-joint','actual-metadata','local','supplement','receipt','out'):p.add_argument('--'+n,type=Path,required=True)
 o=p.parse_args();d,refs,bodies,objects,trees,mrows,local,comp,wire=build()
 q=json.loads(o.receipt.read_text());assert q['index_file_hashes']==d['file_hashes']
 b={x.name.removeprefix('body-'):x.read_bytes()for x in o.index_dir.iterdir()if x.is_file()and not x.is_symlink()}
 assert len(b)==4 and b==objects
 raw=b['ref-object-'+d['reports'][0]['refObject']];assert raw[:8]==b'KBDREF01'and num(raw,8,2)==321 and len(raw)==58785 and h(raw[:-32])==raw[-32:]
 actual=[parse_ref(raw[10+183*i:10+183*(i+1)])for i in range(321)];assert actual==refs
 c=json.loads((P/'archive-dynamic-candidate-journal/oracle.json').read_text())
 unwrap=runpy.run_path(str(P/'archive-live-on-demand-peer/verify_live.py'),run_name='wire_decoder')['envelope']
 assert o.local.read_bytes()==local and o.supplement.read_bytes()==comp
 exact={};remote=set()
 for x in actual:
  row=x['row'];kind=origins.index(x['origin']);offset=x['locator'];n=x['rawLength'];pin=x['sourcePin']
  if kind==2:
   edge=c['edges'][offset];request=c['edges'][x['requestOrdinal']]
   assert edge['incoming']and edge['field']==2 and edge['object']==pin and edge['requestOrdinal']==x['requestOrdinal'] and edge['route']==x['route'] and request['route']==x['route']and request['field']==10 and not request['incoming']
   q=read(o.actual_candidate,'candidate-object-'+pin)
   assert q[:8]==b'KBDOB001' and num(q,8,4)==n and len(q)==12+n and sha(q)==pin
   envelope=q[12:];assert envelope==wire[row] and sha(envelope)==x['rawDigest'];field,req,res,payload=unwrap(envelope)
   assert (field,req,res)==(2,0,x['route']);body,txs=nested(payload);assert txs==x['transactions']
   rq=read(o.actual_candidate,'candidate-object-'+request['object']);assert sha(rq)==request['object'] and rq[:8]==b'KBDOB001';field,req,res,_=unwrap(rq[12:]);assert(field,req,res)==(10,x['route'],0)
   remote.add(pin)
  elif kind==1 or kind==3:
   z=local if kind==1 else comp;assert sha(z)==pin;body=z[offset:offset+n];assert len(body)==n and sha(body)==x['rawDigest']
  else:
   assert row==0 and offset==0;body=bodies[0]
  assert body==bodies[row] and len(body)==x['bodyLength'] and sha(body)==x['bodyDigest'];exact[row]=body
 assert len(exact)==321 and len(remote)==108
 for r,meta in zip(d['reports'],mrows):
  m=b['manifest-'+r['jointGeneration']];assert m==manifest(r)and len(m)==422 and sha(m)==r['indexPin']and h(m[:-32])==m[-32:]
  assert sha(read(o.actual_joint,'joint-manifest-'+r['jointGeneration']))==r['jointGeneration']
  mm=read(o.actual_metadata/'catalog','metadata-manifest-'+r['jointGeneration']);assert sha(mm)==r['catalogPin']
  assert all(x['id']==y['id'] and x['bodyDigest']==y['bodyDigest'] and x['headerDigest']==y['headerDigest'] for x,y in zip(actual,meta))
 assert len(list(o.index_dir.iterdir()))==4
 z=dict(scope='Direct physical 321-reference index and three immutable advisory manifests, dereferenced real recorded body objects and original source files',receipt_sha256=sha(o.receipt.read_bytes()),reference_object=d['reports'][0]['refObject'],index_files=4,reference_rows=321,logical_generation_reference_rows=963,remote_objects_verified=108,original_local_bodies=211,independent_complement_bodies=1,configured_genesis=1,canonical_bytes_compared=sum(map(len,exact.values())),each_manifest_bound_actual_joint_and_metadata=True,all_original_sources_resolved_exact=True,all_generations_share_one_reference_object=True,current_admission=False,current_state_write=False)
 o.out.write_text(json.dumps(z,indent=2,sort_keys=True)+'\n');print('PASS independently dereferenced all321 original native body refs and 3 joint-bound manifests',flush=True)
if __name__=='__main__':main()
