#!/usr/bin/env python3
"""Verify/decode immutable actual observed RPC records, not a fixture issuer."""
from pathlib import Path
import argparse,hashlib,json,zlib,base64
H=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def read_capture():
 m=json.loads((H/'CAPTURE-ENCODING.json').read_text())
 b=(H/'ACTUAL-DYNAMIC-JOINT-BODY-RPC.json.zlib.b64').read_bytes()
 assert len(b)==m['encoded_size_bytes'] and sha(b)==m['encoded_sha256']
 p=base64.b64decode(b''.join(b.split()),validate=True);assert len(p)==m['zlib_size_bytes'] and sha(p)==m['zlib_sha256']
 raw=zlib.decompress(p);assert len(raw)==m['raw_size_bytes'] and sha(raw)==m['raw_sha256'];a=json.loads(raw)
 assert a['official_archival_rpc_cases']==33 and a['actual_official_responses']==343 and a['original_full_bodies']==321 and a['original_full_transactions']==430
 return raw,m
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path);p.add_argument('--check',action='store_true');o=p.parse_args();raw,m=read_capture()
 if o.out:
  with o.out.open('xb') as f:f.write(raw)
 print('Exact observed archive body RPC capture',m['raw_sha256'],len(raw),'bytes')
