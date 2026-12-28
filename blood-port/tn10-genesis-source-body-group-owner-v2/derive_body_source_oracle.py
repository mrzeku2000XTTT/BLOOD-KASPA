#!/usr/bin/env python3
"""Independent source-derived fixed genesis BlockBody and KBRCD002 layout.
Read exact previously pinned public source and retained crate archives only.
No original serializer execution, compiler, network, DB or application data.
"""
import argparse,hashlib,json,re,struct,tarfile
from pathlib import Path
sha=lambda p:hashlib.sha256(p).hexdigest()
def verify_bytes(p,h):
 b=p.read_bytes()
 if sha(b)!=h:raise ValueError('exact source pin mismatch '+p.name)
 return b
def gitblob(b):return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for name in ('rust','node','retained-crates','prior-packet'):ap.add_argument('--'+name,type=Path,required=True)
 args=ap.parse_args();H=Path(__file__).resolve().parent;pins=json.loads((H/'BODY-SOURCE-PINS.json').read_text())
 for n,v in pins['original_source'].items():
  b=verify_bytes(args.rust/n,v['sha256']);assert gitblob(b)==v['git_blob']and len(b)==v['bytes']
 for pkg,v in pins['retained_crates'].items():
  path=args.retained_crates/f'{pkg}.crate';raw=verify_bytes(path,v['archive_sha256']);assert len(raw)==v['archive_bytes']
  with tarfile.open(path,'r:gz')as t:
   for n,f in v['files'].items():
    info=t.getmember(pkg+'/'+n);assert info.isfile()and info.size==f['bytes']
    b=t.extractfile(info).read();assert sha(b)==f['sha256']
 n=pins['public_bootstrap_receipt'];raw=verify_bytes(args.node/n['path'],n['sha256']);assert gitblob(raw)==n['git_blob']and len(raw)==n['bytes']
 public=json.loads(raw)['fixtures']['Testnet10']
 manifest=verify_bytes(args.prior_packet/'PACKAGE-SHA256.txt',pins['parent_source58_manifest'])
 for h,n in (l.split('  ',1)for l in manifest.decode().splitlines()):verify_bytes(args.prior_packet/n,h)
 prior=json.loads((args.prior_packet/'SOURCE-EXPECTED.json').read_text())
 old_pins=json.loads((args.prior_packet/'ORIGINAL-SOURCE-PINS.json').read_text())['node_public_receipts']
 for n,v in old_pins.items():
  b=verify_bytes(args.node/n,v['sha256']);assert gitblob(b)==v['git_blob']
 t=json.loads((args.node/'blood-port/tn10-node-startup/oracle.json').read_text())
 src=(args.rust/'consensus/core/src/config/genesis.rs').read_text().split('pub const TESTNET_GENESIS: GenesisBlock = GenesisBlock {',1)[1].split('pub const SIMNET_GENESIS:',1)[0]
 def field_hash(n):return bytes(int(x,16)for x in re.findall('0x[0-9a-fA-F]+',src.split(n+': Hash::from_bytes([',1)[1].split('])',1)[0]))
 def field_int(n):return int(re.search(r'\b'+n+r':\s*(0x[0-9a-f]+|[0-9]+),',src)[1],0)
 payload=bytes(int(x,16)for x in re.findall(r'0x[0-9a-fA-F]+',src.split('coinbase_payload: &[',1)[1].split('],',1)[0]))
 g=field_hash('hash');merkle=field_hash('hash_merkle_root');ts,bits,nonce,daa,ver=map(field_int,('timestamp','bits','nonce','daa_score','version'));z=bytes(32);o=bytes([254])*32
 root=bytes.fromhex(public['empty_local_muhash'])
 assert len(payload)==33 and public['authenticates_empty']
 tx=struct.pack('<HQQQ',0,0,0,0)+bytes([1])+bytes(19)+struct.pack('<QQ',0,len(payload))+payload
 tid=hashlib.blake2b(tx,key=b'TransactionID',digest_size=32).digest();full=hashlib.blake2b(tx,key=b'TransactionHash',digest_size=32).digest()
 assert len(tx)==95 and tid.hex()==public['genesis_tx_id']and full.hex()==public['genesis_tx_full_hash']and full==merkle
 wire=bytes([10,59,42,22,10,20,1])+bytes(19)+bytes([66,33])+payload
 assert len(wire)==61 and wire.hex()==public['body_fixture']
 body=struct.pack('<Q',1)+tx+struct.pack('<Q',0)+tid;assert len(body)==143
 fixed_head=struct.pack('<HQ',ver,0)+merkle+z+root+struct.pack('<QIQQQQ',ts,bits,nonce,daa,0,0)+z
 assert fixed_head.hex()==public['header_preimage'] and hashlib.blake2b(fixed_head,key=b'BlockHash',digest_size=32).digest()==g
 h=g+struct.pack('<HQ',ver,0)+merkle+z+root+struct.pack('<QIQQ',ts,bits,nonce,daa)+bytes(24)+struct.pack('<Q',0)+z+bytes([250])
 compact=struct.pack('<QQIQ',daa,ts,bits,0)
 q=lambda n:struct.pack('<Q',n)
 gd=lambda parent,full:bytes(32)+parent+(bytes(24)if full else b'')
 tree=lambda parent,end,depth:parent+struct.pack('<QQQ',1,end,depth)
 rows=[(b'\x07',g+bytes(24)),(b'\x0d',g+bytes(40)),(b'\x0a'+q(0),g),(b'\x0e',g),(b'\x32',g),(b'\x20'+g,h),(b'\x09'+g,compact),
 (b'\x05\x00'+g,gd(o,True)),(b'\x06\x00'+g,gd(o,False)),(b'\x12\x00'+g,q(1)+o),(b'\x11\x12'+g,q(1)+o),(b'\x0f\xff'+g,tree(o,1<<63,1)),
 (b'\x03'+g,q(0)),(b'\x04'+g,o+o),(b'\x14'+q(0),g),(b'\x15'+g,q(0)),(b'\x16',q(0)),(b'\x05\x00'+o,gd(z,True)),(b'\x12\x00'+o,q(0)),
 (b'\x0f\xff'+o,tree(z,(1<<64)-2,0)),(b'\x10\xff',o),(b'\x1e\xff'+o+g,b''),(b'\x11\x12'+o,q(0)),(b'\x13\x00'+o+g,b''),(b'\x11\x13'+o+g,b'')]
 row_receipt=lambda rr:[{'key':k.hex(),'width':len(v),'value_sha256':sha(v)}for k,v in rr]
 assert row_receipt(rows)==prior['rows']
 rows2=rows[:14]+[(b'\x02'+g,body)]+rows[14:];assert len(rows2)==26
 missing=[x for x in prior['unavailable_source_derived_selectors']if x!=(b'\x02'+g).hex()]
 assert len(missing)==7
 capture=bytes.fromhex(t['capture_pin']);cp=bytes.fromhex(t['genesis_image_sha256']);proof=bytes.fromhex(t['genesis_proof_pin']);txfull=full
 blob=lambda b:struct.pack('<I',len(b))+b
 def graphrow(is_g):
  x=g if is_g else o;par=o if is_g else z;flag=bytes([int(is_g)])
  rel=(q(1)+o if is_g else q(0))*2
  tr=tree(par,1<<63 if is_g else (1<<64)-2,int(is_g))+(q(0)if is_g else q(1)+g)+q(0)
  return x+flag*3+gd(par,True)+rel+tr+flag+(o+o if is_g else b'')+flag+(q(0)if is_g else b'')
 graph=b'KBGEN001'+g+o+root+capture+cp+proof+blob(fixed_head)+blob(wire)+tid+txfull+q(2)+blob(graphrow(False))+blob(graphrow(True))+g+bytes(24)+o+q(0)+g+g+q(0)+g*4
 assert len(graph)==1421
 def table(magic,rr):
  b=magic+q(1)+hashlib.sha256(graph).digest()+cp+g+struct.pack('<I',len(rr))
  for k,v in rr:b+=struct.pack('<HH',len(k),len(v))+k+v
  return b
 oldtab=table(b'KBRCD001',rows);newtab=table(b'KBRCD002',rows2)
 assert len(oldtab)==prior['table_bytes'] and sha(oldtab)==prior['table_sha256'] and len(newtab)==2173
 def wrap(magic,*parts):
  b=magic+b''.join(parts);return b+hashlib.sha256(b).digest()
 out=[]
 for r in prior['wrapper_pins']:
  ep,clean=r['boot_epoch'],r['clean']
  legacy=wrap(b'KBNODE01',bytes([1,clean]),q(ep),g,root,capture,cp,proof,bytes(178))
  inner=wrap(b'KBNGRP01',struct.pack('<I',len(graph)),legacy,graph)
  old=wrap(b'KBNREC01',struct.pack('<II',len(inner),len(oldtab)),inner,oldtab)
  assert sha(old)==r['sha256']
  new=wrap(b'KBNREC02',struct.pack('<II',len(inner),len(newtab)),inner,newtab);assert len(new)==4074
  out.append({'boot_epoch':ep,'clean':clean,'sha256':sha(new)})
 bodyreceipt={'scope':'SOURCE_DERIVED_FIXED_GENESIS_BODY_BINCODE_LAYOUT_UNRUN','body_fixture_sha256':sha(wire),'body_record_sha256':sha(body),'body_record_bytes':len(body),'tx_id':tid.hex(),'tx_full_hash':full.hex(),'tx_hash_preimage_bytes':len(tx),'payload_sha256':sha(payload),'payload_bytes':len(payload),'original_runtime':False,'original_physical_parity':False,'current_authority':False}
 assert bodyreceipt==json.loads((H/'BODY-SOURCE-EXPECTED.json').read_text())
 return {'status':'SOURCE_DERIVED_BODY_VERSION2_UNRUN','schema_version':2,'generation':1,'body':bodyreceipt,'table_bytes':len(newtab),'table_sha256':sha(newtab),'outer_wrapper_bytes':4074,'wrapper_pins':out,'rows':row_receipt(rows2),'unavailable_source_derived_selectors':missing,'all_old25_rows_byte_exact':True,'all_old6_wrappers_byte_exact':True,'original_physical_parity':False,'current_authority':False}
if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))
