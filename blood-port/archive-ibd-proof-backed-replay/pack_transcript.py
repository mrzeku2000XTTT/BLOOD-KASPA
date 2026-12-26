#!/usr/bin/env python3
"""Pack only raw application events from the actual native transport
receipt; independently compare each exact original expected wire digest.
Does not generate or fetch any received header/body bytes."""
from pathlib import Path
import hashlib,json,argparse
H=Path(__file__).resolve().parent;N=H.parent/'archive-ibd-witness-loopback'
sha=lambda b:hashlib.sha256(b).hexdigest();le=lambda n,w=8:n.to_bytes(w,'little')
def outer(raw):
 p=0;fields=[]
 def var():
  nonlocal p
  n=0
  for i in range(10):
   assert p<len(raw);b=raw[p];p+=1;n|=(b&127)<<(7*i)
   if b<128:
    assert i==0 or b!=0
    return n
  raise ValueError('overflow')
 while p<len(raw):
  k=var();n=var();f=k>>3;w=k&7
  if w==2:
   assert n<=len(raw)-p;v=raw[p:p+n];p+=n
  else:assert w==0;v=n
  fields.append((f,w,v))
 req=res=0;payload=[]
 for f,w,v in fields:
  if f==102:assert w==0 and req==0;req=v
  elif f==101:assert w==0 and res==0;res=v
  else:assert w==2;payload.append((f,v))
 assert len(payload)==1
 return payload[0][0],req,res,payload[0][1]
def find_events(doc):
 # The actual native transport receipt's application event list is unique.
 hits=[]
 def walk(x):
  if isinstance(x,dict):
   for k,v in x.items():
    if k=='events' and isinstance(v,list) and len(v)==139 and all(isinstance(z,dict) and 'wire_hex'in z and 'direction'in z for z in v):hits.append(v)
    else:walk(v)
  elif isinstance(x,list):
   for v in x:walk(v)
 walk(doc);assert len(hits)==1,f'expected unique exact actual raw application events, got {len(hits)}'
 return hits[0]
def pack(receipt:Path):
 doc=json.loads(receipt.read_text());f=json.loads((N/'FIXTURES.json').read_text())
 own=json.loads((H/'fixture-manifest.json').read_text())
 assert doc['protocol']==11 and doc['point_row']==206 and doc['high_row']==320
 assert doc['source_archive_sha256']==f['archive_sha256'] and doc['authority_pin']==f['authority_pin'] and doc['plan_pin']==f['plan_pin']
 assert doc['header_body_order']==f['header_body_order'] and doc['header_chunks']==f['header_chunks'] and doc['body_batches']==f['body_batches'] and doc['body_route']==77
 assert doc['all_actual_server_requests_byte_identical'] and doc['independent_protoc_decode_and_exact_source_wire_match']
 assert not doc['current_admission'] and not doc['full_consensus_validation']

 assert f['header_body_order']==own['ordered_received_rows'] and f['authority_pin']==own['source_header_pin'] and f['body_batches']==[99,16] and f['header_chunks']==[24,24,24,24,19] and f['body_route']==77
 events=find_events(doc);expected=f['app_frames'];assert len(expected)==139
 out=b'KBATRN01'+le(11,2)+le(77,4)+le(len(events),4)
 raws=[]
 for e,ex in zip(events,expected):
  raw=bytes.fromhex(e['wire_hex']);d=sha(raw)
  assert d==e.get('sha256',e.get('wire_sha256'))==ex['wire_sha256'],(e['field'],e['direction'])
  assert len(raw)==ex['wire_bytes'] and e['direction']==ex['direction'] and e['field']==ex['field'] and e['request_id']==ex['request_id'] and e['response_id']==ex['response_id']
  fld,req,res,p=outer(raw);assert (fld,req,res)==(ex['field'],ex['request_id'],ex['response_id'])
  out+=bytes([0 if e['direction']=='send' else 1])+le(len(raw),4)+raw
  raws.append((e['direction'],fld,req,res,raw,p))
 return out,raws,{'actual_transport_receipt_sha256':sha(receipt.read_bytes()),'independent_transport_fixture_manifest_sha256':sha((N/'FIXTURES.json').read_bytes()),'transcript_sha256':sha(out),'bytes':len(out),'events':len(raws)}
def main():
 p=argparse.ArgumentParser();p.add_argument('receipt',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
 out,_,report=pack(a.receipt);a.output.mkdir(parents=True,exist_ok=True);(a.output/'actual-transcript.bin').write_bytes(out);(a.output/'transcript-pin.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(report))
if __name__=='__main__':main()
