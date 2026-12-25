#!/usr/bin/env python3
"""Independent request-only plan; consumer gets no producer response bytes."""
from pathlib import Path
import hashlib,json,argparse,subprocess
H=Path(__file__).resolve().parent;P=H.parent;A=P/'tn10-public-capture24-adapter'
sha=lambda b:hashlib.sha256(b).hexdigest();h=bytes.fromhex;le=lambda n,w:n.to_bytes(w,'little')
def emit(consumer,out):
 m=json.load(open(A/'fixture-manifest.json'))
 pairs=m['pairs'];r=[]
 for p in pairs:
  row=p['row'];route=p['route'];id=h(p['id']);req=(consumer/f'request{row}.wire').read_bytes()
  assert sha(req)==m['files'][f'request{row}.wire']['sha256']
  response=h(m['files'][f'reply{row}.wire']['sha256'])
  r.append((route,id,req,response))
 def pack(items,wrong=False):
  b=b'KBNWIT01'+le(len(items),2)
  for j,(route,id,req,expected)in enumerate(items):
   if wrong and j==0:expected=bytes([expected[0]^1])+expected[1:]
   b+=le(route,4)+id+le(len(req),4)+req+expected
  return b
 files={'witness-plan.bin':pack(r),'wrong-first-response-sha.bin':pack(r,True),'wrong-order.bin':pack(r[1:]+r[:1])}
 out.mkdir(parents=True,exist_ok=True)
 for k,v in files.items():(out/k).write_bytes(v)
 receipt=dict(scope='request-only native local captured witness plan; no response body bytes',capture24_manifest_sha256=sha((A/'fixture-manifest.json').read_bytes()),reference=m['reference_pin'],
  files={k:{'bytes':len(v),'sha256':sha(v)}for k,v in files.items()},
  sequence=[dict(route=rt,id=id.hex(),request_sha256=sha(req),expected_response_sha256=e.hex())for rt,id,req,e in r])
 text=json.dumps(receipt,indent=2)+'\n';(out/'plan-manifest.json').write_text(text)
 return text
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--consumer',type=Path,required=True);p.add_argument('--emit',type=Path,required=True);p.add_argument('--check',action='store_true');a=p.parse_args()
 v=emit(a.consumer,a.emit)
 if a.check:assert v==(H/'plan-manifest.json').read_text()
 else:(H/'plan-manifest.json').write_text(v)
 print('Exact five request IDs/routes and independent expected reply SHA, no reply payload present.')
