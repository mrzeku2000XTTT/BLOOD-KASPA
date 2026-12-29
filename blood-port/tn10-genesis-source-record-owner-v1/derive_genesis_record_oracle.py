#!/usr/bin/env python3
"""Independent static fixed TN10 source-derived record oracle.
Read only supplied exact original source and old published source oracle.
No compiler, original execution, live/current state, network or filesystem DB.
"""
import argparse,hashlib,json,re,struct
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest()
def must_read(p,expected):
 b=p.read_bytes()
 if sha(b)!=expected:raise ValueError(f'source pin mismatch {p.name}')
 return b
def nums(src,fn):
 m=re.search(r'fn '+fn+r'\(\)->Vec<u8>\{\[([\d,]+)\]\}',src)
 if m is None:raise ValueError('missing exact source oracle '+fn)
 return bytes(map(int,m[1].split(',')))
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--rust',required=True,type=Path)
 ap.add_argument('--node',required=True,type=Path,help='exact public source checkout for prior fixed receipt pins')
 ap.add_argument('--prior',required=True,type=Path,help='exact prior focused source stage')
 args=ap.parse_args()
 pins=json.loads((Path(__file__).resolve().parent/'ORIGINAL-SOURCE-PINS.json').read_text())
 for n,v in pins['rust'].items():
  raw=must_read(args.rust/n,v['sha256'])
  assert len(raw)==v['bytes'] and hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==v['git_blob']
 for n,h in pins['prior_stage'].items():must_read(args.prior/n,h)
 public={}
 for n,v in pins['node_public_receipts'].items():
  raw=must_read(args.node/n,v['sha256'])
  assert len(raw)==v['bytes'] and hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==v['git_blob']
  public[n]=json.loads(raw)
 def original(n):return must_read(args.rust/n,pins['rust'][n]['sha256']).decode()
 def prior(n):return must_read(args.prior/n,pins['prior_stage'][n]).decode()
 genesis=original('consensus/core/src/config/genesis.rs').split('pub const TESTNET_GENESIS: GenesisBlock = GenesisBlock {',1)[1].split('pub const SIMNET_GENESIS:',1)[0]
 def hash_field(name):
  s=genesis.split(name+': Hash::from_bytes([',1)[1].split('])',1)[0]
  return bytes(int(x,16)for x in re.findall('0x[0-9a-fA-F]+',s))
 def int_field(name):
  s=re.search(r'\b'+name+r':\s*(0x[0-9a-f]+|[0-9]+),',genesis)[1];return int(s,0)
 g=hash_field('hash');merkle=hash_field('hash_merkle_root')
 root=bytes(int(x,16)for x in re.findall('0x[0-9a-fA-F]+',original('crypto/muhash/src/lib.rs').split('pub const EMPTY_MUHASH: Hash = Hash::from_bytes([',1)[1].split('])',1)[0]))
 z=bytes(32);o=bytes([254])*32
 ts,bits,nonce,daa,ver=map(int_field,('timestamp','bits','nonce','daa_score','version'))
 head=struct.pack('<HQ',ver,0)+merkle+z+root+struct.pack('<QIQQQQ',ts,bits,nonce,daa,0,0)+z
 assert len(head)==182
 graph=prior('startup/genesis_graph_oracle.blood');startup=prior('startup/oracle.blood')
 assert sha(head)==nums(graph,'expected_graph_header_pin').hex()
 level=250
 full=g+struct.pack('<HQ',ver,0)+merkle+z+root+struct.pack('<QIQQ',ts,bits,nonce,daa)+bytes(24)+struct.pack('<Q',0)+z+bytes([level])
 compact=struct.pack('<QQIQ',daa,ts,bits,0)
 assert len(full)==231 and len(compact)==28
 q=lambda n:struct.pack('<Q',n)
 gd=lambda parent,full:bytes(32)+parent+(bytes(24)if full else b'')
 tree=lambda parent,end,depth:parent+struct.pack('<QQQ',1,end,depth)
 rows=[
  (b'\x07',g+bytes(24)),(b'\x0d',g+bytes(40)),(b'\x0a'+q(0),g),(b'\x0e',g),(b'\x32',g),
  (b'\x20'+g,full),(b'\x09'+g,compact),(b'\x05\x00'+g,gd(o,True)),(b'\x06\x00'+g,gd(o,False)),
  (b'\x12\x00'+g,q(1)+o),(b'\x11\x12'+g,q(1)+o),(b'\x0f\xff'+g,tree(o,1<<63,1)),
  (b'\x03'+g,q(0)),(b'\x04'+g,o+o),(b'\x14'+q(0),g),(b'\x15'+g,q(0)),(b'\x16',q(0)),
  (b'\x05\x00'+o,gd(z,True)),(b'\x12\x00'+o,q(0)),(b'\x0f\xff'+o,tree(z,(1<<64)-2,0)),(b'\x10\xff',o),
  (b'\x1e\xff'+o+g,b''),(b'\x11\x12'+o,q(0)),(b'\x13\x00'+o+g,b''),(b'\x11\x13'+o+g,b'')
 ]
 assert len(rows)==25 and len(set(k for k,v in rows))==25
 table=b'KBRCD001'+q(1)+nums(graph,'expected_graph_pin')+nums(startup,'image_pin')+g+struct.pack('<I',len(rows))
 for k,v in rows:table+=struct.pack('<HH',len(k),len(v))+k+v
 unavailable=[b'\x17'+g,b'\x02'+g,b'\x0c',b'\x3c',b'\x4b',b'\x3d',b'\x17'+o,b'\x08'+g]
 assert not set(unavailable)&set(k for k,v in rows)
 # Source-only rederive the previous fixed graph payload and six prior
 # wrappers, then append the table. Both old expected hashes must match.
 u=public['blood-port/genesis-bootstrap/source-receipt.json'];t=public['blood-port/tn10-node-startup/oracle.json']
 r=u['fixtures']['Testnet10'];assert r['authenticates_empty'] and bytes.fromhex(r['header_preimage'])==head and bytes.fromhex(r['genesis_hash'])==g
 capture=bytes.fromhex(t['capture_pin']);cp=bytes.fromhex(t['genesis_image_sha256']);proof=bytes.fromhex(t['genesis_proof_pin'])
 assert cp==nums(startup,'image_pin')
 body=bytes.fromhex(r['body_fixture']);tx=bytes.fromhex(r['genesis_tx_id']);txfull=bytes.fromhex(r['genesis_tx_full_hash'])
 def blob(v):return struct.pack('<I',len(v))+v
 def graphrow(is_g):
  x=g if is_g else o;par=o if is_g else z;flag=bytes([int(is_g)])
  rel=(q(1)+o if is_g else q(0))*2
  tr=tree(par,1<<63 if is_g else (1<<64)-2,int(is_g))+(q(0)if is_g else q(1)+g)+q(0)
  return x+flag*3+gd(par,True)+rel+tr+flag+(o+o if is_g else b'')+flag+(q(0)if is_g else b'')
 payload=b'KBGEN001'+g+o+root+capture+cp+proof+blob(head)+blob(body)+tx+txfull+q(2)+blob(graphrow(False))+blob(graphrow(True))+g+bytes(24)+o+q(0)+g+g+q(0)+g*4
 assert len(payload)==1421 and sha(payload)==nums(graph,'expected_graph_pin').hex()
 def wrap(prefix,*parts):
  b=prefix+b''.join(parts);return b+hashlib.sha256(b).digest()
 old_expected=re.search(r'fn expected_graph_lifecycle_pins\(\)->Vec<Vec<u8>>\{\[(.*)\]\}',graph)[1]
 old_pins=[list(map(int,x.split(',')))for x in re.findall(r'\[([\d,]+)\]',old_expected)]
 result=[]
 for j,(epoch,clean) in enumerate([(1,False),(1,True),(2,False),(2,True),(3,False),(3,True)]):
  legacy=wrap(b'KBNODE01',bytes([1,clean]),q(epoch),g,root,capture,cp,proof,bytes(178))
  old=wrap(b'KBNGRP01',struct.pack('<I',len(payload)),legacy,payload)
  assert len(old)==1853 and bytes.fromhex(sha(old))==bytes(old_pins[j])
  if j==0:assert sha(legacy)==t['markers'][0]['digest']
  new=wrap(b'KBNREC01',struct.pack('<II',len(old),len(table)),old,table)
  assert len(new)==3894
  result.append({'boot_epoch':epoch,'clean':clean,'sha256':sha(new)})

 return {'status':'SOURCE_DERIVED_EXPECTATION_NOT_ORIGINAL_RUNTIME','table_bytes':len(table),'table_sha256':sha(table),
 'outer_wrapper_bytes':16+1853+len(table)+32,'generation':1,'wrapper_pins':result,'rows':[{'key':k.hex(),'width':len(v),'value_sha256':sha(v)}for k,v in rows],
 'unavailable_source_derived_selectors':[x.hex()for x in unavailable],'actual_compiler':False,'actual_runtime':False,'original_physical_parity':False,'current_authority':False}
if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))
