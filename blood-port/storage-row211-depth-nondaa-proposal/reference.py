#!/usr/bin/env python3
"""Original 03/04 modeled-layout predictions, never a database read/write or original bincode test."""
from pathlib import Path
import sys,json,hashlib,re
H=Path(__file__).resolve().parent;R,B,C=map(Path,sys.argv[1:4])
h=lambda raw:hashlib.sha256(raw).hexdigest()
for l in (H/'RUST-SHA256.txt').read_text().splitlines():
 z,n=l.split('  ');assert h((R/n).read_bytes())==z,n
daa=(R/'consensus/src/model/stores/daa.rs').read_text();dep=(R/'consensus/src/model/stores/depth.rs').read_text();origin=(R/'consensus/core/src/blockhash.rs').read_text();reg=(R/'database/src/registry.rs').read_text()
assert 'CachedDbAccess<Hash, Arc<BlockHashSet>, BlockHasher>'in daa and 'DatabaseStorePrefixes::NonDaaMergeset.into()'in daa
assert 'BlockHashSet = HashSet<Hash, BlockHasher>'in (R/'consensus/core/src/lib.rs').read_text()
assert re.search(r'struct BlockDepthInfo\s*\{\s*merge_depth_root: Hash,\s*finality_point: Hash,\s*\}',dep)
assert 'pub const ORIGIN: Hash = Hash::from_bytes([0xfe; HASH_SIZE]);'in origin and 'pub const NONE: Hash = Hash::from_bytes([0u8; HASH_SIZE]);'in origin
assert re.search(r'NonDaaMergeset\s*=\s*3,',reg)and re.search(r'BlockDepth\s*=\s*4,',reg)
g=json.loads((B/'frozen-proposal/EXPECTED-GD-ROW.json').read_text());d=json.loads((B/'frozen-proposal/depth/EXPECTED-DEPTH-ROW.json').read_text());j=json.loads((B/'frozen-proposal/EXPECTED-JOIN.json').read_text())
live=json.loads((B/'NATIVE-REVIEW.json').read_text());assert live['pins']['gd_row_pin']==g['row_pin']and live['pins']['depth_row_pin']==d['row_pin'] and live['pins']['join_pin']==j['join_pin']
store=json.loads((C/'VERIFY.json').read_text());assert store['row211']==g['id'] and store['physical_families']['03']==store['physical_families']['04']==0
assert g['row']==d['row']==211 and g['point']==d['point']==206 and g['id']==d['id'] and g['non_daa']==[]
assert g['declared_pruning']==d['declared_point']!=g['point_id'] and g['point_id']==d['point_id']
assert d['merge_origin'] and d['finality_origin'] and d['merge_root']is None and d['finality']is None
nd=bytes(8);ori=bytes([0xfe])*32;depth=ori+ori;mine=bytes.fromhex(d['reference_merge_root']);final=bytes.fromhex(d['reference_finality']);assert mine!=ori and final!=ori
tests=[('positive_modeled',nd,depth,True),('missing_set',b'',depth,False),('trailing_set',nd+b'\0',depth,False),
('nonempty_set',(1).to_bytes(8,'little')+bytes.fromhex(g['direct_parents'][0]),depth,False),('huge_count',bytes([255])*8,depth,False),
('missing_depth',nd,depth[:31],False),('trailing_depth',nd,depth+b'\0',False),('NONE_not_ORIGIN',nd,bytes(64),False),
('wrong_source_declared0_roots',nd,mine+final,False),('wrong_single_declared0_root',nd,ori+final,False),('wrong_context_point',nd,bytes.fromhex(g['point_id'])+ori,False),
('wrong_numeric_model_sentinel',nd,(3056).to_bytes(32,'little')+ori,False)]
rows=[]
for n,x,y,ok in tests:
 assert (x==nd and y==depth)==ok
 rows.append(dict(case=n,non_daa_sha=h(x),depth_sha=h(y),accepted_modeled_layout=ok))
print(json.dumps(dict(scope='modeled row211 p206 original field-layout expectations only',id=g['id'],join_pin=j['join_pin'],non_daa_key='03'+g['id'],depth_key='04'+g['id'],original_non_daa_type='Arc<BlockHashSet>',original_depth_fields=['merge_depth_root','finality_point'],original_reserved_origin_hex=ori.hex(),non_daa_layout_length=8,non_daa_layout_sha=h(nd),depth_layout_length=64,depth_layout_sha=h(depth),processing_point=g['point_id'],declared_point=g['declared_pruning'],source_declared_depth_hashes=[d['reference_merge_root'],d['reference_finality']],model_origin_both=True,actual_prior_non_daa_empty=True,actual_physical_03_04_count=0,reference_controls=rows,original_serializer_executed=False,new_blood_compiled=False,actual_write=False,actual_status=False,current_admission=False),sort_keys=True,indent=2))
