#!/usr/bin/env python3
"""Test-only compact byte corpus from exact prior pinned original fixture.
No execution of source, no parsing consensus, no authority issuer.
"""
from pathlib import Path
import argparse,re,struct,hashlib,json
H=Path(__file__).resolve().parent;P=H.parent
SOURCE='ddcf81b376629e8eb0b5a37bc4b38a3315f3e2934e7946d00c5328f91264bbf1'
SHA='f7c5bebea0f82986bab2c0e58d370504abcb11e490e93aeed5bd263d25973b73'
SIZE=5334102
def build():
 raw=(P/'archive-continuous-pruning-full'/'source-fixture.blood.native').read_bytes()
 assert hashlib.sha256(raw).hexdigest()==SOURCE
 pat=rb'^fn src(\d+)\(\)->kaspa\.archive_context\.SourceBlock\{kaspa\.archive_context\.SourceBlock\{id:bytes\(\[([0-9,]+)\]\),header_preimage:unhex\(b"([0-9a-f]+)"\),body_wire:unhex\(b"([0-9a-f]+)"\)\}\}$'
 rows=list(re.finditer(pat,raw,re.M));assert len(rows)==5000
 out=bytearray(b'KBCHFX01'+struct.pack('<I',len(rows)))
 for i,m in enumerate(rows,1):
  n,idb,hh,bb=m.groups();assert int(n)==i
  idb=bytes(map(int,idb.split(b',')));h=bytes.fromhex(hh.decode());b=bytes.fromhex(bb.decode())
  assert len(idb)==32 and 1<=len(h)<=65536 and 1<=len(b)<=1048576
  out+=idb+struct.pack('<II',len(h),len(b))+h+b
 return bytes(out)
def emit(dst):
 out=build();actual=hashlib.sha256(out).hexdigest()
 print(f'Test-only exact canonical original corpus rows=5000 bytes={len(out)} sha256={actual}',flush=True)
 if True:
  assert len(out)==SIZE and actual==SHA
 if dst is not None:
  dst=Path(dst).absolute();dst.write_bytes(out)
  (dst.parent/'joint'/'fixture_path.blood').write_text('namespace kaspa.full_archive_joint\npriv fn fixture_path()->str{'+json.dumps(str(dst))+'}\n')
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--emit',type=Path);o=a.parse_args();emit(o.emit)
