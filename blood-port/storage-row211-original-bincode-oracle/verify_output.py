#!/usr/bin/env python3
"""Hash actual bincode adapter results and match independently predicted layout.
Actual raw values are not published as a database dump or write plan.
"""
from pathlib import Path
import sys,json,hashlib,struct
RAW,LAYOUT,COMPACT,GD=map(Path,sys.argv[1:])
a=dict(l.split('=',1)for l in RAW.read_text().splitlines());assert len(a)==71
sha=lambda b:hashlib.sha256(b).hexdigest()
bytes_=lambda k:bytes.fromhex(a[k])
h=lambda k:sha(bytes_(k))
p=json.loads(LAYOUT.read_text());g=json.loads(GD.read_text());rec=json.loads(COMPACT.read_text())
for x in rec['records']:
 k=f'COMPACT_HEADER_{x["row"]}'
 assert a[k]==x['value'] and len(bytes_(k))==28
for k,n,z in [('HEADER211','predicted_header_layout_sha',500),('COMPACT_HEADER_211','compact_header_layout_sha',28),('COMPACT_GD_211','compact_ghost_layout_sha',64)]:
 assert h(k)==p[n] and len(bytes_(k))==z
hashes=set();expected={bytes.fromhex(x['id']):x['size']for x in g['sparse']}
for i in range(24):
 raw=bytes_(f'GD_RAW_{i}');norm=bytes_(f'GD_NORMALIZED_{i}')
 assert len(raw)==320 and len(norm)==328 and h(f'GD_NORMALIZED_{i}')==p['normalized_ghost_pin']
 # Independent parse of real bincode raw bytes, not merely adapter assertion.
 score=int.from_bytes(raw[:8],'little');work=raw[8:32][::-1].hex();sp=raw[32:64].hex();assert (score,work,sp)==(g['score'],g['work_be'],g['selected'])
 b=64;ordered=[]
 for field in ('blues','reds'):
  n=int.from_bytes(raw[b:b+8],'little');b+=8;got=[raw[b+j*32:b+(j+1)*32].hex() for j in range(n)];b+=n*32
  assert got==g[field]
 n=int.from_bytes(raw[b:b+8],'little');b+=8;assert n==len(expected)
 seen={}
 for j in range(n):
  key=raw[b:b+32];size=int.from_bytes(raw[b+32:b+34],'little');b+=34
  assert key not in seen;seen[key]=size
 assert seen==expected and b==len(raw)
 assert norm[:8]==b'KBH211G1';hashes.add(sha(raw))
assert int(a['HEADER_PREFIX_REFUSALS'])==500 and int(a['GD_PREFIX_REFUSALS'])==320
assert all(int(a[k])==1 for k in ('TRAILING_DEFAULT_ACCEPTS','MALFORMED_RLE_DECODE_ACCEPTS','CHANGED_HASH_DECODE_ACCEPTS','DUPLICATE_MAP_DECODE_ACCEPTS'))
assert int(a['GD_RAW_UNIQUE'])==len(hashes)==4 and int(a['GD_NORMALIZED_UNIQUE'])==1
print(json.dumps(dict(scope='actual pinned serde/bincode execution of source-extracted original field declarations and binary methods; not full original Kaspa crate or database',original_rust='2607c4629fe3eddad4e957247c6955358fc96e04',real_bincode='1.3.3',real_serde='1.0.228',real_serde_derive='1.0.228',raw_output_sha=sha(RAW.read_bytes()),source_extracted_original_types=True,bincode_library_executed=True,full_original_kaspa_crate_executed=False,rocksdb_executed=False,original_physical_rows_present=False,full_row211_header_len=500,full_row211_header_sha=h('HEADER211'),compact_row211_header_sha=h('COMPACT_HEADER_211'),compact_header_exact_rows=13,compact_row211_gd_sha=h('COMPACT_GD_211'),full_row211_gd_len=320,gd_permutations=24,gd_raw_unique_count=len(hashes),gd_raw_shas=sorted(hashes),gd_normalized_len=328,gd_normalized_sha=h('GD_NORMALIZED_0'),strict_truncated_header_prefix_refusals=500,strict_truncated_gd_prefix_refusals=320,strict_trailing_refused=True,default_trailing_accepted=True,derived_malformed_rle_accepted=True,derived_changed_cached_hash_accepted=True,derived_duplicate_gd_map_key_accepted=True,actual_status=False,actual_write=False,current_admission=False),sort_keys=True,indent=2))
