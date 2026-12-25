#!/usr/bin/env python3
"""Independent empty known-genesis physical state + existing WAL anchor.
No current UTXO data or live network. Actual configured genesis proof pins
from previously verified original source gate, not synthesized authority.
"""
import argparse,hashlib,json,zlib
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent
sha=lambda b:hashlib.sha256(b).hexdigest();hx=bytes.fromhex;le=lambda n,w=8:int(n).to_bytes(w,'little');crc=lambda b:le(zlib.crc32(b),4)
f=P/'tn10-current-checkpoint-import-gate/oracle.json';assert sha(f.read_bytes())=='2c4a02110cae6369f6edf6211f4c435e68faf738bbe0fc7c6f0d9b81a4e57e15'
l=json.loads(f.read_text())['local'];im=b'KBP10DB!'+bytes([1])+le(0)+le(0,4);im+=crc(im);assert sha(im)==l['physical_image_pin']
wal=b'KBPWAL01'+le(0)+crc(im[:-4]);wal+=crc(wal)
review=sha(b'KBGLW001'+b''.join(hx(l[k])for k in ('review_pin','genesis','root','artifact_pin'))+hx(sha(im))+hx(sha(wal))+bytes([1,0,0]))
out=dict(scope='Exact already known configured local TN10 genesis lab state only, no active import/adoption',local_review_pin=l['review_pin'],genesis=l['genesis'],root=l['root'],artifact_pin=l['artifact_pin'],image_pin=sha(im),image_hex=im.hex(),wal_pin=sha(wal),wal_hex=wal.hex(),receipt_pin=review)
a=argparse.ArgumentParser();a.add_argument('--record',action='store_true');a.add_argument('--source',type=Path);z=a.parse_args();s=json.dumps(out,indent=2,sort_keys=True)+'\n'
if z.record:(H/'oracle.json').write_text(s)
else:assert (H/'oracle.json').read_text()==s
if z.source:
    t='namespace kaspa.tn10_import_fixture\n'
    for k in ('wal_pin','receipt_pin','image_hex','wal_hex'):t+=f'priv fn lab_{k}()->Vec<u8>{{unhex(b"{out[k]}")}}\n'
    z.source.write_text(t)
print('Independent exact genesis lab state',len(im),'bytes WAL',len(wal),'receipt',review,flush=True)
