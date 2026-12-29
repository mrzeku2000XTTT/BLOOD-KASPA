#!/usr/bin/env python3
"""Static exact held-candidate framing oracle from retained public source.
No PoW computation/search, compiler, runtime, file DB or network.
Previously retained levels are expected controls, not new PoW evidence.
"""
import argparse,hashlib,json,re,struct
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--node',required=True,type=Path);a=ap.parse_args()
 p=json.loads((Path(__file__).resolve().parent/'CANONICAL-SOURCE-PINS.json').read_text())
 for n,q in p['pins'].items():
  b=(a.node/n).read_bytes();assert len(b)==q['bytes']and sha(b)==q['sha256']and hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==q['git_blob']
 text=(a.node/'blood-port/tn10-genesis-linear-header-validator/oracle_tests.blood').read_text()
 clock=1798150300000;rows=[]
 for k,level in [('real_8',15),('real_0',17)]:
  line=next(x for x in text.splitlines()if x.startswith('fn '+k+'('))
  a,b=[bytes.fromhex(z)for z in re.findall(r'unhex\(b"([0-9a-f]+)"\)',line)]
  assert len(a)==32 and hashlib.blake2b(b,key=b'BlockHash',digest_size=32).digest()==a
  pin=hashlib.sha256(b'KBORDI01'+struct.pack('<QB',clock,level)+a+hashlib.sha256(b).digest()).digest()
  pre=b'KBCAND02'+bytes([4])+struct.pack('<QB',clock,level)+pin+a+struct.pack('<I',len(b))+b
  enc=pre+hashlib.sha256(pre).digest()
  assert len(enc)==len(b)+118
  rows.append((a,b,pin,enc,level))
 def manifest(rows,rev,prev):
  body=b'KBCAT002'+struct.pack('<Q',rev)+prev+bytes(153)+struct.pack('<H',len(rows))
  for a,b,pin,enc,level in sorted(rows,key=lambda r:r[0]+bytes([4])+r[2]+bytes(4)):
   body+=a+bytes([4])+pin+struct.pack('<QI',(1<<64)-1,0)+hashlib.sha256(enc).digest()+struct.pack('<I',len(enc))
  return body+hashlib.sha256(body).digest()
 m0=manifest(rows[:1],0,bytes(32));m1=manifest(rows,1,hashlib.sha256(m0).digest())
 return {'scope':'STATIC_EXPECTATIONS_FROM_RETAINED_GENUINE_HEADERS_AND_PRIOR_PROOF_LEVELS_UNRUN','replay_clock_ms':clock,'candidates':[{'id':r[0].hex(),'preimage_bytes':len(r[1]),'preimage_sha256':sha(r[1]),'measured_level_expected':r[4],'source_pin':r[2].hex(),'object_bytes':len(r[3]),'object_sha256':sha(r[3])}for r in rows],'manifest0_bytes':len(m0),'manifest0_sha256':sha(m0),'manifest1_bytes':len(m1),'manifest1_sha256':sha(m1),'new_pow_run':False,'new_compiler':False,'new_runtime':False,'current_authority':False}
if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))
