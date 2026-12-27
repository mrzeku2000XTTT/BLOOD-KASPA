#!/usr/bin/env python3
"""Cross-check original source rule shapes, exact earlier native baseline, original-source serde output pins."""
from pathlib import Path
import sys,hashlib,json,gzip,re
H=Path(__file__).resolve().parent;R,ARC,NATIVE,ROOT_RUN,RUSTREC,LAYOUT=map(Path,sys.argv[1:])
sha=lambda b:hashlib.sha256(b).hexdigest()
for x in (H/'ORIGINAL-SHA256.txt').read_text().splitlines():
 z,n=x.split('  ');assert sha((R/n).read_bytes())==z,n
gd=(R/'consensus/src/model/stores/ghostdag.rs').read_text();proc=(R/'consensus/src/processes/ghostdag/protocol.rs').read_text()
pr=(R/'consensus/src/pipeline/header_processor/pre_ghostdag_validation.rs').read_text();post=(R/'consensus/src/pipeline/header_processor/post_pow_validation.rs').read_text()
head=(R/'consensus/core/src/header.rs').read_text();hh=(R/'consensus/core/src/hashing/header.rs').read_text();hashsrc=(R/'crypto/hashes/src/lib.rs').read_text();core=(R/'consensus/core/src/lib.rs').read_text()
assert 'mergeset_blues.push(selected_parent)' in gd and 'blues_anticone_sizes.insert(selected_parent, 0)'in gd
assert 'blues_anticone_sizes.insert(block, blue_anticone_size)'in gd and 'blues_anticone_sizes.insert(*blue, size + 1)'in gd
assert 'self.mergeset_blues.len() + self.mergeset_reds.len()'in gd
assert 'fn check_blue_candidate(' in proc and 'new_block_data.mergeset_blues.len() as KType == k + 1' in proc
assert '*candidate_blue_anticone_size > k' in proc and 'candidate_blues_anticone_sizes.insert(peer, peer_blue_anticone_size)'in proc
assert 'if mergeset_size > mergeset_size_limit'in post and 'parent.is_origin()'in pr
assert 'parents.len() > u8::MAX as usize' in head and 'MAX_UNCOMPRESSED_PARENTS: usize = u8::MAX as usize * 2048' in head
assert 'last_parents == parents' in head and 'cumulative_level <= last_cumulative_level' in head
assert 'header.parents_by_level.expanded_iter()' in hh and '.write_blue_work(header.blue_work)' in hh and 'block_level'not in hh
assert 'self.iter_le_u64().for_each(|x| x.hash(state));'in hashsrc and 'fn write_u64(&mut self, v: u64)' in core
assert sha(ARC.read_bytes())=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
with gzip.open(ARC,'rt')as f: cfg=json.loads(next(f))
assert cfg['max_block_level']==254 and cfg['skip_proof_of_work']and cfg['blockrate']['ghostdag_k']==20 and cfg['blockrate']['mergeset_size_limit']==64 and cfg['blockrate']['max_block_parents']==81
l=json.loads(LAYOUT.read_text());r=json.loads(RUSTREC.read_text());n=json.loads((NATIVE/'NATIVE-REVIEW.json').read_text());root=json.loads(ROOT_RUN.read_text());driver=(NATIVE/'cross211_driver.blood').read_text()
for z in (n,root):
 assert z['native_record_preview_executed']and z['positive_cross_reads']==4 and z['strict_fixed_pow_actual_failed_before_physical_lookup']
 assert not any(z[k]for k in ('actual_status','actual_write','current_admission','physical_commit_available','common_consensus_generation','original_serializer_verified','whole_ordinary_dispatcher_executed'))
for k in ('binary_sha256','expected_actual_cross_pins','strict_fixed_pow_actual_failed_before_physical_lookup','physical_fixture_pins','positive_cross_reads'):
 assert n[k]==root[k]
for a,b in [('full_row211_header_sha','predicted_header_layout_sha'),('compact_row211_header_sha','compact_header_layout_sha'),('compact_row211_gd_sha','compact_ghost_layout_sha'),('gd_normalized_sha','normalized_ghost_pin')]:
 assert r[a]==l[b] and r[a]in driver
assert r['full_row211_header_len']==l['predicted_header_layout_length']==500 and r['gd_normalized_len']==l['normalized_ghost_length']==328
assert r['full_row211_gd_len']==320 and r['gd_raw_unique_count']==4
assert 'let stop:[u8;5]=[1,3,4,5,7]' in driver
print(json.dumps(dict(original_hash=sha((H/'ORIGINAL-SHA256.txt').read_bytes()),original_config_archive_sha=sha(ARC.read_bytes()),native_driver_sha=sha(driver.encode()),native_receipt_sha=sha((NATIVE/'NATIVE-REVIEW.json').read_bytes()),root_read_receipt_sha=sha(ROOT_RUN.read_bytes()),native_reference_binary_sha=n['binary_sha256'],prior_native_record_cross_reads=4,prior_root_cross_reads=4,actual_bincode_digest_fields_match_native_preview_assertions=4,full_original_serializer_was_independent=True,prior_native_physical_record_commit=False,new_compilation=False,new_native_tests=False,ordinary_admission=False,current_admission=False,source_rule_shapes=dict(k=20,blue_count_max=21,mergeset_including_selected_max=64,ordinary_sparse_max=421,sparse_row211_shape_max=43,original_max_expanded_refs=522240,diagnostic_max_expanded_refs=384,original_levels_max=255),scope='source audit of exact upstream + previously executed native and Rust receipts; proposed corrective code not compiled'),sort_keys=True,indent=2))
