#!/usr/bin/env python3
"""In-memory source-only package reconciliation and reference pin check. No compiler, source stage output, database mutation or network."""
from pathlib import Path
from collections import Counter
import argparse,hashlib,json,re,struct,binascii
S=lambda b:hashlib.sha256(b).hexdigest()
def load(p):return p.read_bytes()
def exact(p,z):
 b=load(p);assert S(b)==z,(str(p),S(b),z);return b
def files(root,ledger,ledger_pin):
 raw=exact(ledger,ledger_pin); out={}
 for l in raw.decode().splitlines():
  z,name=l.split('  ',1);assert name not in out;out[name]=exact(root/name,z)
 return out
def order(src,keys):
 a=[src.index(x) for x in keys];assert a==sorted(set(a)),keys
 return a

def main(a):
 R,B,P,W,Q,PORT,U,PR=(Path(n)for n in (a.rust,a.semantic_stage,a.semantic_package,a.physical_stage,a.physical_package,a.port,a.physical_review,a.physical_proposal))
 verified_rust={
 'consensus/src/pipeline/header_processor/processor.rs':'71c5f6385ffb24ed0a2e457d93d10bbf16d0f8c8d1eb65f36223cbede27a5c0c',
 'consensus/src/pipeline/header_processor/pre_ghostdag_validation.rs':'7a1ca0ec2032d5fd8ed042c30d2ec1bb070a51ba1b918b6d48c68d07083fb767',
 'consensus/src/pipeline/header_processor/pre_pow_validation.rs':'eb7fff5ab623244161ccb68ef9b4e3c67d6900c7dc2607e39e39ea667ffc3c04',
 'consensus/src/pipeline/header_processor/post_pow_validation.rs':'0858b59dd43b1435ee548ee5af97320fca6b8c70b9bde51b9cef49d5b016e970',
 'consensus/pow/src/lib.rs':'5bd2384bf40b6fe087d66c7227179450a02d928cf480b5a4338c7fde79bb10bb',
 'consensus/core/src/blockstatus.rs':'2d46d1d123bad0ebaf5c6881f95e778a56ca453e38129651ab30210bb564de73',
 'consensus/src/model/stores/statuses.rs':'55117edd6809f6a6321f5eff1321b755543f039c0f5657aad2d04cc2603df9bf',
 'consensus/src/model/stores/headers.rs':'8395c48905a442b0eff6ae2c671ff5cab07f4a0a664c2c2bf2dbbd291cb84dc0',
 'consensus/src/model/stores/ghostdag.rs':'9d031f8e587fb7de2015b39ac694d30a6b0c7da0a2e6b5b74a28ce750d328bb4'}
 rs={k:exact(R/k,v).decode()for k,v in verified_rust.items()}
 pref='consensus/src/pipeline/header_processor/'
 hp=rs[pref+'processor.rs']
 sections={
 'ordinary_dispatch':(hp.split('fn process_header(',1)[1].split('fn validate_header(',1)[0], ['pruning_lock.blocking_read()', 'statuses_store.read().get(header.hash)', 'Some(StatusInvalid)', 'Some(status)', 'None => {}','BlockTask::Ordinary', 'self.validate_header(header)?','self.commit_header(ctx, header);','BlockTask::Trusted','self.validate_trusted_header(header)?']),
 'ordinary_validation':(hp.split('fn validate_header(',1)[1].split('fn validate_trusted_header(',1)[0],['self.validate_header_in_isolation(header)?','self.validate_parent_relations(header)?','self.build_processing_context(header, block_level)','self.ghostdag(&mut ctx);','self.pre_pow_validation(&mut ctx, header)?','self.post_pow_validation(&mut ctx, header)','self.statuses_store.write().set(ctx.hash, StatusInvalid)']),
 'isolation':(rs[pref+'pre_ghostdag_validation.rs'].split('fn validate_header_in_isolation(',1)[1].split('fn validate_parent_relations(',1)[0],['self.check_header_version(header)?','self.check_block_timestamp_in_isolation(header)?','self.check_parents_limit(header)?','Self::check_parents_not_origin(header)?','self.check_pow_and_calc_block_level(header)']),
 'parents':(rs[pref+'pre_ghostdag_validation.rs'].split('fn validate_parent_relations(',1)[1].split('fn check_header_version(',1)[0],['self.check_parents_exist(header)?','self.check_parents_incest(header)?']),
 'parent_status_scan':(rs[pref+'pre_ghostdag_validation.rs'].split('fn check_parents_exist(',1)[1].split('fn check_parents_incest(',1)[0],['for parent in header.direct_parents()', 'None => missing_parents.push(*parent)', 'Some(StatusInvalid)', 'return Err(RuleError::InvalidParent(*parent))','Some(_)','if !missing_parents.is_empty()','Err(RuleError::MissingParents(missing_parents))']),
 'pre_pow':(rs[pref+'pre_pow_validation.rs'].split('fn pre_pow_validation(',1)[1].split('fn check_pruning_violation(',1)[0],['self.check_pruning_violation(ctx)?','self.check_difficulty_and_daa_score(ctx, header)?']),
 'daa_bits':(rs[pref+'pre_pow_validation.rs'].split('fn check_difficulty_and_daa_score(',1)[1],['let daa_window = self.window_manager.block_daa_window(ghostdag_data)?','daa_window.daa_score != header.daa_score','calculate_difficulty_bits(ghostdag_data, &daa_window)','ctx.mergeset_non_daa = Some','header.bits != expected_bits','ctx.block_window_for_difficulty = Some']),
 'post_pow':(rs[pref+'post_pow_validation.rs'].split('fn post_pow_validation(',1)[1].split('fn check_median_timestamp(',1)[0],['self.check_blue_score(ctx, header)?','self.check_blue_work(ctx, header)?','self.check_median_timestamp(ctx, header)?','self.check_mergeset_size_limit(ctx)?','self.check_bounded_merge_depth(ctx)?','self.check_indirect_parents(ctx, header)']),
 'commit':(hp.split('fn commit_header(',1)[1].split('fn commit_trusted_header(',1)[0],['WriteBatch::default()', 'ghostdag_store.insert_batch','block_window_cache_for_difficulty.insert','block_window_cache_for_past_median_time.insert','daa_excluded_store.insert_batch','headers_store.insert_batch','depth_store.insert_batch','StagingReachabilityStore::new','unordered_mergeset_without_selected_parent','reachability::add_block','hst_write.get','if SortableBlock::new','reachability::is_chain_ancestor_of','reachability::hint_virtual_selected_parent','hst_write.set_batch','relations_write.insert_batch','reachability_relations_write.insert_batch','self.statuses_store.set_batch','staging.commit(&mut batch)','self.db.write(batch)','drop(reachability_write)','drop(statuses_write)','drop(reachability_relations_write)','drop(relations_write)','drop(hst_write)'])}
 for _,(source,k)in sections.items():order(source,k)
 assert sections['commit'][0].count('self.db.write(batch)')==1
 assert 'passed || self.skip_proof_of_work' in rs[pref+'pre_ghostdag_validation.rs']
 assert 'max_block_level as i64 - pow.bits() as i64' in rs['consensus/pow/src/lib.rs']
 assert 'return (max_block_level, true); // Genesis' in rs['consensus/pow/src/lib.rs']
 statuses=re.findall(r'^    (Status\w+),$',rs['consensus/core/src/blockstatus.rs'],re.M)
 assert statuses==['StatusInvalid','StatusUTXOValid','StatusUTXOPendingVerification','StatusDisqualifiedFromChain','StatusHeaderOnly']
 # Verify exact prior source stages; no writing staging directories.
 old_sem=files(B,P/'FINAL-STAGE-SHA256.txt','28ad652d4b12b67d2d9cac63c809e1669c05407b10c28418c1ea6495825a1f7b')
 old_phys=files(W,Q/'STAGED-SHA256.txt','035ed11ae455c964e4831f42737e3c1a73ad73552beee37ee949a2f0a3f0e507')
 assert (len(old_sem),len(old_phys))==(345,51)
 shared={n.split('/',1)[1]:v for n,v in old_sem.items()if n.startswith('header/')}
 physical_header={n.split('/',1)[1]:v for n,v in old_phys.items()if n.startswith('header-parser/')}
 assert all(physical_header[n]==v for n,v in shared.items())
 assert set(physical_header)-set(shared)=={'parser_tests.blood'}
 conflicts={}
 for x,y in [('persist/codec.blood','utxo-persistence/codec.blood'),('journal/journal.blood','storage-journal/journal.blood')]:
  assert old_sem[x]!=old_phys[y];conflicts[x]={'semantic_sha':S(old_sem[x]),'physical_sha':S(old_phys[y])}
 assert b'KBP10DB!'in old_sem['persist/codec.blood']and b'KBHCDAT1'in old_phys['utxo-persistence/codec.blood']
 assert b'k > 37' in old_sem['journal/journal.blood'] and b'k > 66' in old_phys['storage-journal/journal.blood']
 assert b'pub fn replay_at(' not in old_sem['journal/journal.blood']and b'pub fn replay_at(' in old_phys['storage-journal/journal.blood']
 # Mechanical source-only namespace-isolation plan for prior fixture code; no new read entry yet.
 # Rename names in the isolated physical closure ONLY. Keep both schemas and every non-name byte unchanged.
 replacements={b'kaspa_utxo_persistence':b'kaspa_compact_fixture_persistence',b'kaspa_storage_journal':b'kaspa_compact_fixture_journal',b'kaspa.persist':b'kaspa.compact_fixture_persist',b'kaspa.journal':b'kaspa.compact_fixture_journal'}
 roots={'utxo-persistence':'compact-fixture-persist','storage-journal':'compact-fixture-journal','app':'compact-header-index','versioned-store-keys':'versioned-store-keys'}
 overlay={};counts=Counter()
 for n,b in old_phys.items():
  if '/'not in n:continue
  first,tail=n.split('/',1)
  if first not in roots:continue
  x=b
  for prev,new in replacements.items():
   count=x.count(prev);counts[prev.decode()]+=count;x=x.replace(prev,new)
  assert not any(p in x for p in replacements),(n,'old name remained')
  reverse=x
  for prev,new in replacements.items():reverse=reverse.replace(new,prev)
  assert reverse==b,(n,'non-name byte altered')
  path=roots[first]+'/'+tail;assert path not in old_sem and path not in overlay;overlay[path]=x
 assert len(overlay)==41
 assert b'KBHCDAT1' in overlay['compact-fixture-persist/codec.blood']
 assert b'KBPWAL01' in overlay['compact-fixture-journal/journal.blood']
 # Shared parser, exact manifest dependency graph, no duplicate package IDs.
 sem_workspace=old_sem['workspace.blood'];anchor=b'"independent211"]';assert sem_workspace.count(anchor)==1
 new_workspace=sem_workspace.replace(anchor,b'"independent211","compact-fixture-persist","compact-fixture-journal","versioned-store-keys","compact-header-index"]')
 combined={**old_sem,**overlay,'workspace.blood':new_workspace}
 names={};deps={}
 for n,b in combined.items():
  if not n.endswith('/package.blood'):continue
  m=re.search(rb'\bname\s*:\s*"([^"]+)"',b);assert m,n
  name=m.group(1).decode();assert name not in names,(name,n,names.get(name));names[name]=n
  deps[name]=[d.decode()for d in re.findall(rb'Dep\s*\{\s*name\s*:\s*"([^"]+)"',b)]
 added=['kaspa_compact_fixture_persistence','kaspa_compact_fixture_journal','kaspa_versioned_store_keys','kaspa_compact_header_index'];assert all(n in names for n in added)
 assert all(dep in names for n in added for dep in deps[n]);assert 'kaspa_header_parser' in deps['kaspa_compact_header_index']
 assert 'kaspa_utxo_persistence' in names and 'kaspa_storage_journal' in names
 assert all(d not in ['kaspa_utxo_persistence','kaspa_storage_journal'] for n in added for d in deps[n])
 # Three *proposed* additive source files, reviewed against exact sibling pins.
 plan=json.loads(exact(PR/'PROPOSED-PINS.json','b3714300ac73492fac422452ea0fe38ff4faa026df346e1e1d8818389e9025ce'))
 assert plan['source_only'] and not plan['compiled'] and not plan['same_process_combined_stage']
 preview=exact(PR/'full_header_gd_preview.blood','7b85eca9e2dcd3d0e89ff947ac446ab94682e1e5c38717261143c1b9103409d8')
 owner=exact(PR/'candidate_snapshot.blood','b0d2bcf02e041fc09f3858aca3b35ce270a52295b6c0806301e3bf38976e6fe4')
 owner_new=owner
 for prev,new in replacements.items():owner_new=owner_new.replace(prev,new)
 assert not any(p in owner_new for p in replacements)
 reverse=owner_new
 for prev,new in replacements.items():reverse=reverse.replace(new,prev)
 assert reverse==owner
 joined=exact(Path(__file__).resolve().parent/'coherent_header211.blood','097e7bff54e3138afed764d035f823802ab339e2c1e9da3c6e5338734df17578')
 assert all(s in joined for s in [b'j:JoinedHeader211',b'priv physical:kaspa.compact_header_index.CoherentCandidateSnapshot',b'header211_record_preview(j)',b'coherent_candidate_snapshot(dir,active,rev,want,g.id,archive)',b'candidate_snapshot_recheck(snapshot)',b'common_consensus_generation:false',b'actual_status:false',b'actual_write:false',b'current_admission:false'])
 for src in (joined,preview,owner):assert not any(s in src for s in (b'kaspa.persist.Row{',b'append_commit',b'write_durable',b'StatusHeaderOnly',b'create_pair'))
 manifest=combined['complete/package.blood'];assert S(manifest)=='65aafdcc36bdb88646bded48144f7486f2803751ceba1962be1e19c6252627f2'
 anchor=b'Dep{name:"kaspa_archive_complete_ibd"}]}';assert manifest.count(anchor)==1
 direct=manifest.replace(anchor,b'Dep{name:"kaspa_archive_complete_ibd"},Dep{name:"kaspa_header_parser"},Dep{name:"kaspa_public_pow_validation"}]}')
 assert S(direct)==plan['coordinator']['complete/package.blood']
 tail=b'Dep{name:"kaspa_public_pow_validation"}]}';assert direct.count(tail)==1
 new_complete=direct.replace(tail,b'Dep{name:"kaspa_public_pow_validation"},Dep{name:"kaspa_compact_header_index",caps:[.Fs]}]}')
 additions={'compact-header-index/candidate_snapshot.blood':owner_new,'complete/full_header_gd_preview.blood':preview,'complete/coherent_header211.blood':joined}
 for n in additions:assert n not in combined
 future={**combined,**additions,'complete/package.blood':new_complete};assert len(future)==389
 future_pins={n:S(b)for n,b in sorted({**overlay,'workspace.blood':new_workspace,**additions,'complete/package.blood':new_complete}.items())}
 complete_ledger=''.join(f'{S(v)}  {n}\n' for n,v in sorted(future.items())).encode()
 # New runtime fixed-PoW measurement is NOT performed; compare prior original independently pinned reference.
 raw=exact(PORT/'archive-context-windows/source-receipt.json','f9a979ba652f1972ac7eb6bea7d4c3c2e31a3d79c073c3f14b96fef8165ec1c4');ref=json.loads(raw)['frames'][210]
 gp=json.loads(exact(P/'frozen-proposal/EXPECTED-GD-ROW.json','53fb1536bf703538461b69744df1450c5ad1ad823da95fd348e5f67537022af2'))
 dp=json.loads(exact(P/'frozen-proposal/depth/EXPECTED-DEPTH-ROW.json','e72948f9f6637ad9ae44a6825b2b39f85e1c76c84f6df5318901922840c1ecbe'))
 nr=json.loads(exact(P/'NATIVE-REVIEW.json','2a6e687dc4c1955f791269b3e6ec1a0303a257c373cf77dd85c38af0e831de9f'))
 sr=json.loads(exact(U/'VERIFY.json','30a53234aa5ffcde40434cea1c5e71f672442fc2ec9445c2612ea26c2eb429fa'))
 assert gp['row']==ref['row']==211 and gp['id']==ref['id']==sr['row211']==dp['id'];assert gp['row_pin']==nr['pins']['gd_row_pin']and dp['row_pin']==nr['pins']['depth_row_pin']
 assert gp['bits']==ref['bits']==sr['actual_compact_fields']['bits'] and gp['score']==ref['blue_score']==sr['actual_compact_fields']['score'] and ref['timestamp']==sr['actual_compact_fields']['timestamp'] and gp['daa']==ref['window']['daa_score']==sr['actual_compact_fields']['daa']
 work=int.from_bytes(bytes.fromhex(ref['evaluated_pow_le']),'little');bits=ref['bits'];target=(bits&0x007fffff)<<(8*((bits>>24)-3));level=max(254-work.bit_length(),0)
 assert work>target and ref['pow_meets_target'] is False and level==ref['block_level']==0 and len(gp['expanded_parents'])==ref['header_parent_levels']==7
 assert sr['physical_families']['17']==0 and sr['physical_families']['20']==0 and sr['physical_families']['0500']==0
 assert all(not x[k]for x in [sr,nr]for k in ('actual_status','actual_write','current_admission'))
 # Exact retained fixture bytes are pinned and read only; this derives expected future cross-observation pins.
 # No Blood owner is run, no database handle/transaction/recovery is opened.
 D=Path(a.physical_fixture);checkpoint=exact(D/'header-index.cp','aacd941676910a2d90b98f2b9220bba0a377762f33060cb11ee83b05e77aa702');wal=exact(D/'header-index.wal',sr['wal_sha'])
 crc=lambda x:struct.pack('<I',binascii.crc32(x)&0xffffffff)
 assert checkpoint[:9]==b'KBHCDAT1\x01'and checkpoint[-4:]==crc(checkpoint[:-4]) and wal[:8]==b'KBPWAL01'and wal[16:20]==checkpoint[-4:]and wal[20:24]==crc(wal[:20])
 assert all(b>>4==10 for b in wal[24:])and (len(wal)-24)%2==0
 stream=bytes(((a&15)<<4)|(b&15)for a,b in zip(wal[24::2],wal[25::2]));p=0;gen=[S(b'KBHCGEN1'+checkpoint)];prior=checkpoint
 while p<len(stream):
  frame=stream[p:];assert frame[:4]==b'FRM1'and frame[8:12]==crc(frame[:8]);n=struct.unpack_from('<I',frame,4)[0];end=12+n;assert frame[end:end+4]==crc(frame[:end]);body=frame[12:end];p+=end+4
  old,new,oc,nc,rm,ad,l=struct.unpack_from('<QQIIHHI',body);assert old==len(gen)-1 and new==old+1
  img=body[-l:];assert img[:9]==b'KBHCDAT1\x01'and img[-4:]==crc(img[:-4])and oc==int.from_bytes(prior[-4:],'little')and nc==int.from_bytes(img[-4:],'little')
  assert int.from_bytes(img[9:17],'little')==new;gen.append(S(b'KBHCGEN1'+img));prior=img
 assert p==len(stream) and len(gen)==20 and gen[19]==sr['existing_generation']
 layout=json.loads(exact(PR/'EXPECTED-LAYOUT.json','b82154e73fc3f2934204832a931af8ac80cd7b5e544c4b5ffabe217372655829'))
 assert not layout['original_serializer_verified'] and not layout['native_preview_executed'] and layout['block_level']==level
 assert layout['id']==gp['id']and layout['join_pin']==nr['pins']['join_pin']and layout['evaluated_pow_le_prior']==ref['evaluated_pow_le']
 cross_pins={}
 for rev in (2,19):
  payload=b'KBH211X1'+bytes.fromhex(''.join([nr['pins']['join_pin'],gp['source'],'6433399f4bb735394818ce02a6cd92453231846e7685a72791a26cb9398abf25',gp['id'],gp['preimage_digest'],gen[19],gen[rev],S(checkpoint),S(wal)]))+struct.pack('<QQ',rev,19)+bytes.fromhex(''.join([layout['predicted_header_layout_sha'],layout['normalized_ghost_pin'],layout['compact_header_layout_sha'],layout['compact_ghost_layout_sha'],layout['evaluated_pow_le_prior']]))
  cross_pins[str(rev)]={'generation':gen[rev],'expected_cross_observation_pin':S(payload)}
 assert S(load(D/'header-index.cp'))==S(checkpoint) and S(load(D/'header-index.wal'))==S(wal)
 # The only new source stage; never copy a cache or alter the old stages.
 stage=Path(a.stage);existing=stage.exists()
 if not existing:stage.mkdir()
 else:assert {str(f.relative_to(stage))for f in stage.rglob('*')if f.is_file()}==set(future)
 assert S(complete_ledger)=='cb63c59310f0250d67371c063a2a63a1b78ebd859097c6ec1acccba1455dce47'
 for n,b in future.items():
  destination=stage/n
  if existing:assert destination.read_bytes()==b,n
  else:
   destination.parent.mkdir(parents=True,exist_ok=True)
   with destination.open('xb')as f:f.write(b)
 return {'scope':'Source-only in-memory reconciliation and prior receipt comparison; no staged source emitted, compile, new runtime, database mutation or authority', 'semantic_stage_files_checked':len(old_sem),'physical_stage_files_checked':len(old_phys),'original_source_pins':verified_rust,'original_order_check_count':sum(len(k)for _,k in sections.values()),'original_stage_groups_checked':list(sections),'original_block_status_order':statuses,'production_header_shared_files':sorted(shared),'physical_parser_only_test_not_copied':'parser_tests.blood','conflicts':conflicts,
 'renamed_physical_source_files_in_memory':len(overlay),'identifier_replacement_counts':dict(counts),'mechanical_output_pins':{n:S(b)for n,b in sorted({**overlay,'workspace.blood':new_workspace}.items())},'proposed_package_dependencies':{name:deps[name]for name in added},'combined_unique_packages_before_new_coordinator':len(names),'proposed_total_in_memory_sources':len(future),'proposed_stage_ledger_sha256':S(complete_ledger),'proposed_overlay_source_pins':future_pins,'proposed_new_complete_package_sha256':S(new_complete),'proposed_record_preview_executed':False,'proposed_combined_runtime_executed':False,
 'row211_expected_fixed_pow':{'pow_le':ref['evaluated_pow_le'],'target_be':target.to_bytes(32,'big').hex(),'max_block_level':254,'pow_bit_length':work.bit_length(),'block_level':level,'claimed_target_met':False,'actual_runtime_recomputed':False,'strict_ordinary_expected':'InvalidPoW','expanded_header_levels':len(gp['expanded_parents'])},'actual_prior_semantic_join_pin':nr['pins']['join_pin'],'actual_prior_physical_generation':sr['existing_generation'],'distinct_owner_source_container_pins':{'semantic':gp['source'],'physical':'6433399f4bb735394818ce02a6cd92453231846e7685a72791a26cb9398abf25'},'expected_cross_owner_observations_not_executed':cross_pins,'physical_fixture_checkpoint_sha':S(checkpoint),'physical_fixture_wal_sha':S(wal),'physical_fixture_bytes_unchanged':True,'predecessor_status_rows_present':0,'full_header_rows_present':0,'full_ghostdag_rows_present':0,'fully_qualified_snapshot':False,'actual_status':False,'actual_write':False,'current_admission':False,'physical_commit_available':False}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('rust');p.add_argument('semantic_stage');p.add_argument('semantic_package');p.add_argument('physical_stage');p.add_argument('physical_package');p.add_argument('port');p.add_argument('physical_review');p.add_argument('physical_proposal');p.add_argument('physical_fixture');p.add_argument('stage');args=p.parse_args();print(json.dumps(main(args),sort_keys=True,indent=2))
