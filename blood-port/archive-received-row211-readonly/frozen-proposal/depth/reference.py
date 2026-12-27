#!/usr/bin/env python3
"""Read-only independent source/reference pin for intended depth projection.
Prior sparse/depth receipt values are not new execution or authority.
"""
from pathlib import Path
import sys,hashlib,json
P,A=(Path(x).resolve()for x in sys.argv[1:3]);sha=lambda x:hashlib.sha256(x).hexdigest();le=lambda x:int(x).to_bytes(8,'little')
def pin(f,z):assert sha(f.read_bytes())==z,(f,sha(f.read_bytes()))
def rd(f):return json.loads(f.read_text())
pin(P/'archive-live-contextual-depth/source-receipt.json','cd201308e5863fd9cad4cfa4dde5416552ceeb38daff28e2f44f4a51abe2266e')
pin(P/'archive-retained-ghostdag-context/source-receipt.json','23127fcdbdd3f764592d3ae72e4386e831045181131630cc649e897da736f4d2')
d=rd(P/'archive-live-contextual-depth/source-receipt.json');gd=rd(P/'archive-retained-ghostdag-context/source-receipt.json');row=next(x for x in d['records']if x['row']==211)
assert row['merge_root']==row['finality']==3056 and row['original_merge_root']==81 and row['original_finality']==6 and row['known_future_parents']==1 and row['selected_contains_point'] and not row['trusted_overlap']
s=gd['supplement']['results'][0];b=gd['baseline']['results'][0]
assert s['row']==b['row']==211 and s['sp']==206 and s['derived_pmt']==1231006606918 and b['derived_pmt']is None
# Existing physical archive source has canonical identical row IDs. No corpus is copied.
a=A.read_bytes();assert sha(a)=='6433399f4bb735394818ce02a6cd92453231846e7685a72791a26cb9398abf25'
assert a[:8]==b'KBPFAU01'and int.from_bytes(a[8:16],'little')==1200
pos=16;ids=[];raws={}
for i in range(321):
 id=a[pos:pos+32];n=int.from_bytes(a[pos+32:pos+40],'little');raw=a[pos+40:pos+40+n];pos+=40+n
 assert hashlib.blake2b(raw,key=b'BlockHash',digest_size=32).digest()==id
 ids.append(id)
 if i==211:raws[211]=raw
assert ids[211].hex()==row['id']
parents=[ids[i]for i in [206,205,204]]
raw=raws[211];num_levels=int.from_bytes(raw[2:10],'little');num_parent=int.from_bytes(raw[10:18],'little')
assert num_levels==len(s['parents'])and num_parent==len(parents)
assert raw[18:18+32*num_parent]==b''.join(parents)
# Row211 has header-declared genesis, but same reviewed processing point206.
assert raw[-32:]==ids[0]
p=b'KBRD2111'+bytes.fromhex(d['source']+d['original_context']+d['header_pin']+d['trusted_pin']+d['digest'])
p+=b''.join(le(v)for v in [211,206,320]);p+=ids[211]+ids[206]+ids[320]+ids[206]+ids[0]
p+=le(len(parents))+b''.join(parents)+le(1)+bytes([1,1,1])+ids[81]+ids[6]
r=dict(scope='source-only expected diagnostic, not new native test or physical records',source=d['source'],original_context=d['original_context'],header_pin=d['header_pin'],trusted_pin=d['trusted_pin'],range_digest=d['digest'],row_pin=sha(p),row=211,point=206,high=320,id=ids[211].hex(),point_id=ids[206].hex(),high_id=ids[320].hex(),selected=ids[206].hex(),declared_point=ids[0].hex(),direct_parents=[x.hex()for x in parents],known_future_parents=1,selected_contains_point=True,merge_origin=True,finality_origin=True,merge_root=None,finality=None,reference_merge_root=ids[81].hex(),reference_finality=ids[6].hex(),archive_only=True,actual_valid_status=False,current_allowed=False)
print(json.dumps(r,sort_keys=True,indent=2))
