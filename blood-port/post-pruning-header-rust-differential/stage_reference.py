#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,runpy,argparse
H=Path(__file__).resolve().parent;P=H.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
Q=P/'pruning-apply-rust-reference-differential'
assert sha((Q/'SOURCE-SHA256.txt').read_bytes())=='0becbe4127a094db4646b6ff0052c2e827f44ebb9736f8e1438ed415c860dae3'
for line in (Q/'SOURCE-SHA256.txt').read_text().splitlines():
 digest,rel=line.split(maxsplit=1);assert sha((Q/rel).read_bytes())==digest,rel
prior=runpy.run_path(str(Q/'stage_reference.py'),run_name='prior_apply_stage');extract=prior['extract']
PINS={'consensus/src/pipeline/header_processor/pre_pow_validation.rs':'eb7fff5ab623244161ccb68ef9b4e3c67d6900c7dc2607e39e39ea667ffc3c04',
'consensus/src/pipeline/header_processor/post_pow_validation.rs':'0858b59dd43b1435ee548ee5af97320fca6b8c70b9bde51b9cef49d5b016e970',
'consensus/src/pipeline/header_processor/pre_ghostdag_validation.rs':'7a1ca0ec2032d5fd8ed042c30d2ec1bb070a51ba1b918b6d48c68d07083fb767',
'consensus/src/pipeline/header_processor/processor.rs':'71c5f6385ffb24ed0a2e457d93d10bbf16d0f8c8d1eb65f36223cbede27a5c0c',
'consensus/src/processes/parents_builder.rs':'718685cc2b92454640e45235011d2c76e194f619aca3db1226d77938893e931e',
'consensus/src/processes/pruning.rs':'672951c18621b507617b7a5e68bdae2ee0d29962357d092b879236b34886bcf4',
'consensus/src/processes/block_depth.rs':'8431326df4e7e8974a19bbbf8caa78d720e4d6d0ec3aa79fe4525222709b8e8e',
'consensus/src/pipeline/virtual_processor/utxo_validation.rs':'dc018541a13ddf7f06eaae96d6f427eff57d3ab63302cfab3fc5bbbcd8bcd2a0',
'protocol/flows/src/ibd/flow.rs':'c04e5ea78cb883f2b0b17ed9edf21a412efca6d161dfade41b7023001d0e7fc7'}
def stage(ref,dst):
 prior['stage'](ref,dst)
 a={}
 for k,v in PINS.items():b=(ref/k).read_bytes();assert sha(b)==v,k;a[k]=b.decode()
 pre,post,iso,proc,parents,prune,depth,qualification,ibd=a.values()
 # Every selected method body exact except explicit dependency type substitutions
 # in ParentsManager: SmallVec -> Vec; std ordered map adapters below.
 parts=[(pre,['pub(super) fn pre_pow_validation(','fn check_pruning_violation(','fn check_difficulty_and_daa_score(']),
 (post,['pub fn post_pow_validation(','pub fn check_median_timestamp(','pub fn check_mergeset_size_limit(','fn check_blue_score(','fn check_blue_work(','pub fn check_indirect_parents(','pub fn check_bounded_merge_depth(']),
 (iso,['pub(super) fn validate_header_in_isolation(','pub(super) fn validate_parent_relations(','fn check_header_version(','fn check_block_timestamp_in_isolation(','fn check_parents_limit(','fn check_parents_not_origin(','fn check_parents_exist(','fn check_parents_incest(']),
 (proc,['fn validate_header(','fn validate_trusted_header(','fn build_processing_context(','fn collect_known_direct_parents(','fn ghostdag('])]
 methods='\n'.join(extract(src,k)for src,ks in parts for k in ks).replace('pub(super) fn','pub(crate) fn').replace('Ordering::Relaxed','AtomicOrdering::Relaxed')
 d={'header_methods.rs':'impl HeaderProcessor{\n'+methods+'\n}\n',
 'retained_parents.rs':'impl RetainedParents{\n'+'\n'.join(extract(parents,k)for k in ['pub fn calc_block_parents(','pub fn parents_at_level<']).replace('SmallVec<[Hash; 1]>','Vec<Hash>').replace('smallvec!','vec!').replace('SmallVec::with_capacity','Vec::with_capacity')+'\n}\n',
 'retained_depth.rs':extract(depth,'enum BlockDepthType {')+'\nimpl RetainedDepth{\n'+'\n'.join(extract(depth,k)for k in ['pub fn calc_merge_depth_root(','pub fn calc_finality_point(','fn calculate_block_at_depth(','pub fn kosherizing_blues<'])+'\n}\n',
 'prune_methods.rs':extract(prune,'pub struct PruningPointReply {')+'\nimpl SampleManager{\n'+'\n'.join(extract(prune,k)for k in ['pub fn expected_header_pruning_point(','pub fn is_pruning_sample(','fn finality_score('])+'\n}\nimpl ChainQualification{\n'+extract(qualification,'fn verify_header_pruning_point(')+'\n}\n'}
 for n,s in d.items():(dst/n).write_text(s)
 g=(ref/'consensus/src/model/stores/ghostdag.rs').read_bytes();assert sha(g)=='9d031f8e587fb7de2015b39ac694d30a6b0c7da0a2e6b5b74a28ce750d328bb4';g=g.decode()
 w=(ref/'consensus/src/processes/window.rs').read_bytes();assert sha(w)=='c6f5861d40cabc098cd91ab1e9cd63ed5710854aa311246588a5b6a8e53431dd';w=w.decode();w=w[w.rindex('fn calculate_difficulty_bits('):]
 q=dst/'ghostdag_data.rs';q.write_text(q.read_text()+'\nimpl GhostdagData{'+extract(g,'pub fn to_compact(')+'}\n'+extract(g,'impl From<&GhostdagData> for CompactGhostdagData {'))
 q=dst/'window_selected.rs';q.write_text(q.read_text()+'\nimpl<T:GhostdagStoreReader,U:BlockWindowCacheReader+BlockWindowCacheWriter,V:HeaderStoreReader,W:DaaStoreReader> SampledWindowManager<T,U,V,W>{'+extract(w,'fn calculate_difficulty_bits(').replace('fn calculate_difficulty_bits','pub(crate) fn calculate_difficulty_bits')+'}\n')
 s=(dst/'reference.rs').read_text()
 s=s.replace('pub struct Header{pub hash:Hash,','pub struct Header{pub hash:Hash,pub version:u16,')
 s=s.replace('Header{hash:id,blue_score:score','Header{hash:id,version:VERSIONS[i as usize],blue_score:score')
 s=s.replace('InsufficientDaaWindowSize(usize)}','''InsufficientDaaWindowSize(usize),WrongBlockVersion(u16,u16),TimeTooFarIntoTheFuture(u64,u64),NoParents,InvalidParent(Hash),MissingParents(Vec<Hash>),InvalidParentsRelation(Hash,Hash),PruningViolation(Hash),UnexpectedHeaderDaaScore(u64,u64),UnexpectedDifficulty(Hash,u32,u32),TimeTooOld(u64,u64),MergeSetTooBig(u64,u64),UnexpectedHeaderBlueScore(u64,u64),UnexpectedHeaderBlueWork(BlueWorkType,BlueWorkType),UnexpectedIndirectParents(TwoDimVecDisplay,TwoDimVecDisplay),ViolatingBoundedMergeDepth,WrongHeaderPruningPoint(Hash,Hash)}''')
 # Source fixture builds prior exact complete reference. At the exact
 # p206/p602 original structural call, exercise fresh post-apply cold
 # validation before original structural negatives, without mutating it.
 mark='let actual_reach=a.reachability_relations_store.read().0.read().inserted.clone();'
 assert mark in s
 s=s.replace(mark,'post_apply_case(r,&a,point,relay,&trusted,ix,hs);\n '+mark)
 # Capture all qualification sample links from actual complete original
 # source before point fixtures; never use them in cold header replay.
 mark='let mut output=b"KBAPPLY1".to_vec();le(&mut output,2);'
 s=s.replace(mark,mark+'\n let samples=SampleManager::new(genesis,hdr.clone());samples.pruning_samples_store.put(genesis,genesis);')
 mark='assert_eq!((b,dw.daa_score),(h.bits,h.daa_score));assert!(pmt<h.timestamp);'
 assert mark in s
 s=s.replace(mark,mark+'\n  let qualified=ChainQualification{pruning_point_manager:samples.clone()}.verify_header_pruning_point(&h,g.to_compact()).unwrap();samples.pruning_samples_store.put(h.hash,qualified.pruning_sample);')
 mark='let args:Vec<_>=std::env::args().collect();assert_eq!(args.len(),3);'
 assert mark in s
 s=s.replace(mark,mark+'POST_OUT.with(|p|*p.borrow_mut()=Some(Path::new(&args[2]).to_path_buf()));')
 (dst/'reference.rs').write_text(s+(H/'post_reference.rs').read_text())
 (dst/'post-source-pins.json').write_text(json.dumps(dict(original=PINS,prior_apply_ledger=sha((Q/'SOURCE-SHA256.txt').read_bytes()),staged={x.name:sha(x.read_bytes())for x in sorted(dst.glob('*.rs'))}),indent=2,sort_keys=True)+'\n')
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);a.add_argument('--reference',default=P.parent,type=Path);x=a.parse_args();stage(x.reference,x.stage)
