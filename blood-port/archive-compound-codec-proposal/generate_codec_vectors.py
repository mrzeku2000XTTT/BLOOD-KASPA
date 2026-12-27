#!/usr/bin/env python3
"""Independent original v0 preimage source-derived synthetic codec vectors."""
from pathlib import Path
import hashlib,json,sys
out,receipt=map(Path,sys.argv[1:])
q=lambda n,w=8:n.to_bytes(w,'little')
def preimage(n,mass,for_id=False):
 b=q(0,2)+q(n)
 for i in range(n):b+=bytes([42])*32+q(i,4)+q(0)+(b''if for_id else b'\x01')+q(0)
 script=b'\x20'+bytes(range(32))+b'\xac'
 b+=q(1)+q(1000000)+q(0,2)+q(len(script))+script+q(0)+bytes(20)+q(0)+q(0)
 if not for_id and mass:b+=q(mass)
 return b
def b2(b,k):return hashlib.blake2b(b,key=k,digest_size=32).digest()
def bloodarr(a):return '['+','.join(map(str,a))+']'
vec=[];lines=['namespace kaspa.body']
for n,mass in [(1,0),(128,0),(129,0),(446,123),(446,0)]:
 raw=preimage(n,mass);idp=preimage(n,mass,True)
 assert len(raw)==114+53*n+(8 if mass else 0)
 i=b2(idp,b'TransactionID');f=b2(raw,b'TransactionHash')
 vec.append(dict(input_count=n,storage_mass=mass,canonical_bytes=len(raw),canonical_sha256=hashlib.sha256(raw).hexdigest(),id=i.hex(),full_hash=f.hex()))
 kind='vm'if n==1 else'native'
 lines.extend([f'test "{kind} synthetic original v0 restricted relay bytes {n} mass {mass}" {{',
  f'    let t=relay_shape_fixture({n},{mass})',
  '    let .Some(raw)=kaspa.txlab.archive_unsigned_relay_preimage(t,false) else{assert false;return}',
  f'    assert raw.len()=={len(raw)}&&std.crypto.sha256(raw)=={bloodarr(hashlib.sha256(raw).digest())}',
  f'    assert kaspa.txhash.archive_unsigned_relay_id(t)==.Some({bloodarr(i)})',
  f'    assert kaspa.txhash.archive_unsigned_relay_full_hash(t)==.Some({bloodarr(f)})',
  '    assert parse_archive_unsigned_relay(raw).is_some()','}'])
out.write_text('\n'.join(lines)+'\n')
receipt.write_text(json.dumps(dict(vectors=vec,fixture='public synthetic outpoints (not a real transaction or authority)'),indent=2)+'\n')
