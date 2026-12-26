#!/usr/bin/env python3
"""Independent actual-format cold receipt and full original scope7 inverse
physical oracle. No prior raw observed capture input."""
from pathlib import Path
import hashlib,json,runpy,sys
D=Path(__file__).resolve().parent;P=D.parent;S=P/'archive-sparse-mixed-admission';sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda b:hashlib.sha256(b).digest();hx=bytes.fromhex;le=lambda n,w=8:n.to_bytes(w,'little')
def pack_cold(oracle,oldpin,seed,nonce,nonces,response,events,source_receipt,body,route):
 b=b'KBDCRF01'+hx(oldpin)+hx(oracle['source_sha'])+le(seed,2)+le(11,4)+le(nonce)+le(len(response),4)+response
 for peer,n in enumerate(nonces):b+=bytes([232+peer])*16+le(n)
 b+=le(len(events),4)
 for e in events:
  w=hx(e['wire_hex']);b+=bytes([e['peer'],e['direction']=='recv'])+le(len(w),4)+w
 b+=hx(source_receipt)+hx(body)+hx(route)
 return b+h(b)
def pointer(pin):
 b=b'KBDCRP01'+hx(pin);return b+h(b)
def physical_all(recorded,route):
 f=S/'physical_oracle.py';s=f.read_text()
 a=" rep('for rev,row in enumerate((211,320,211)):','for rev,row in enumerate((211,320)):')\n";assert s.count(a)==1;s=s.replace(a,'')
 a=" a=s.index(' assert len(out[1]');b=s.index('\\n objects=',a);s=s[:a]+\" assert len(out[1]['added'])==40 and sum(out[1]['mapRemoved'])==1 and sum(out[1]['mapAdded'])==81\"+s[b:]\n";assert s.count(a)==1;s=s.replace(a,'')
 a="route=[211,320],archive_proof_identity";assert s.count(a)==1;s=s.replace(a,"route=[211,320,211],archive_proof_identity")
 g={'__file__':str(f),'__name__':'independent_scope7_inverse'};exec(compile(s,str(f),'exec'),g);d,objects=g['build'](recorded,route);assert len(d['generations'])==3
 assert d['generations'][0]['root']==d['generations'][2]['root'] and d['generations'][0]['selectedIDs']==d['generations'][2]['selectedIDs'] and d['generations'][2]['count']==203
 return d,objects,g['verify_physical']
