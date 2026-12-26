#!/usr/bin/env python3
"""Read only actual observed isolated native wire, verify independent plan.
No reconstruction/substitution of response bytes and no peer activity."""
from pathlib import Path
import json,hashlib,sys
H=Path(__file__).resolve().parent;P=H.parent;W=P/"archive-trusted-witness-loopback"
sha=lambda b:hashlib.sha256(b).digest();le=lambda n:int(n).to_bytes(8,"little");hx=bytes.fromhex;blob=lambda b:le(len(b))+b
cap=W/"ACTUAL-TRUSTED.json";fixture=W/"FIXTURES.json"
assert sha(cap.read_bytes()).hex()=="fe4ac4bf13830d9a96e83c1158060e356246fa39f302d529fcd7097eb0a252bf"
assert sha(fixture.read_bytes()).hex()=="ef9bf89473adbee06be2a97e9a785a581da90d32133602ded4a962efd0895814"
j=json.load(open(cap));f=json.load(open(fixture));assert j["pins"]==f["pins"] and j["point"]==206 and j["relay"]==657 and j["protocol"]==11
assert j["full_rows"]==f["full_rows"] and j["tail_rows"]==f["tail_rows"] and j["metadata_count"]==len(f["metadata_rows"])==77
def parse(w):
 p=0
 def var():
  nonlocal p
  n=0
  for i in range(10):
   b=w[p];p+=1;n|=(b&127)<<(7*i)
   if b<128:return n
  assert False
 k=var();assert k%8==2
 n=var();assert n==len(w)-p
 return k//8,w[p:]
actual=[];chunks=[];fields=[]
for i,(e,m) in enumerate(zip(j["events"],f["cases"]["11"])):
 assert {k:v for k,v in e.items()if k!="wire_hex"}==m
 w=hx(e["wire_hex"]);assert len(w)==m["bytes"] and sha(w).hex()==m["sha256"]
 field,payload=parse(w);assert field==m["field"] and e["request_id"]==e["response_id"]==0
 if field==66:chunks.append(payload)
 fields.append(field);actual.append(w)
assert len(actual)==len(j["events"])==len(f["cases"]["11"])==57 and fields==[40,47,66,66,66,67]+[51]*50+[37]
pin=sha(b"KBATRW01"+le(len(actual))+b"".join(bytes([0 if i==0 else 1])+blob(w)for i,w in enumerate(actual))).hex()
chunk_pin=sha(b"KBTCW001"+le(len(chunks))+b"".join(map(blob,chunks))).hex()
assert chunk_pin==j["pins"]["chunk_pin"]
r=json.load(open(P/"archive-retained-header-context/source-receipt.json"))
assert r["source"]==j["pins"]["archive_sha"] and r["descriptor"]==j["pins"]["descriptor_sha"] and r["cover"]==j["pins"]["cover_sha"] and r["wire"]==chunk_pin
out='namespace kaspa.scalable_proof\npriv fn actual_received_frames()->Vec<Vec<u8>>{['+",\n".join('unhex(b"'+w.hex()+'")'for w in actual)+']}\n'
out+=f'priv fn observed_expected_pin()->Vec<u8>{{unhex(b"{pin}")}}\n'
out+=f'priv fn retained_expected_pin()->Vec<u8>{{unhex(b"{r["report_digest"]}")}}\n'
result=dict(scope="Actual observed isolated native original Custom450 skip-PoW trusted-data transport, original wire retained cache reference verification, no current",
 source_capture_sha256=sha(cap.read_bytes()).hex(),independent_plan_file_sha256=sha(fixture.read_bytes()).hex(),capture_pin=pin,event_count=len(actual),bytes=sum(map(len,actual)),metadata_chunks_sha256=[sha(x).hex()for x in chunks],
 wire_pin=chunk_pin,full_rows=j["full_rows"],tail_rows=j["tail_rows"],metadata_rows=len(f["metadata_rows"]),descriptor=r["descriptor"],cover=r["cover"],retained_receipt=r["report_digest"],
 baseline_blocked=r["baseline"]["blocked"]["row"],reference_supplement=len(r["supplement"]),repaired_new_contexts=r["restored"]["new"],actual_body_count=len(f["full_rows"]))
for name,value in [("observed_fixture.blood",out),("source-receipt.json",json.dumps(result,sort_keys=True,indent=2)+"\n")]:
 p=H/name
 if "--check" in sys.argv:assert p.read_text()==value
 else:p.write_text(value)
print(result)
