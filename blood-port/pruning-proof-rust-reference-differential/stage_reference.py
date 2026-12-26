#!/usr/bin/env python3
"""Checksum-pin exact original pruning proof builder/validator methods."""
from pathlib import Path
import hashlib,json,runpy
from argparse import ArgumentParser
H=Path(__file__).resolve().parent; P=H.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
prior=P/'ghostdag-rust-reference-differential'/'stage_reference.py'
wide=P/'contextual-rust-reference-differential'/'stage_reference.py'
assert sha(prior.read_bytes())=='6d2ccf67ae43dcd3d2f9ff7bc9f3c025bb40ab0eb46c05c174a512e6250e5673'
assert sha(wide.read_bytes())=='bd22711394cb010dd21278a58761ec7f24e31410d8bcd66d8e23d739fb63f799'
g=runpy.run_path(str(prior),run_name='prior_ghostdag_stage');w=runpy.run_path(str(wide),run_name='prior_wide_stage')
extract=g['extract']
PINS={
'utils/src/vec.rs':'48b2c3cab5673b8fe78a0424d74bffde5f412b82ae73ef471a745b4033d89cbb',
'consensus/core/src/header.rs':'386a4fe50109c203a62b2f2549bb3a8c651482dbac5537ec35c6795312005d33',
'consensus/src/processes/pruning_proof/build.rs':'37f4cb144cffd281a01300a722f2585680052cc5f8f3057c135a400cd3466fdf',
'consensus/src/processes/pruning_proof/validate.rs':'b63bb0528b6288a02bb45a51d6153bca76abcb511ffce157c749882d7578ca3f',
'consensus/src/processes/pruning_proof/mod.rs':'ae927a8e3b80238b6de406cea26ef2965e18b6010518d6c7edbe64670e3993c3',
'consensus/src/model/stores/pruning.rs':'fe30dc53ec76383de7d18158f029330419e8f4971783b089a5d4ef2c20823966',
'consensus/src/processes/parents_builder.rs':'718685cc2b92454640e45235011d2c76e194f619aca3db1226d77938893e931e',
'utils/src/binary_heap.rs':'613f923a6ae76e9bf81fe33d516406cbb00f15f3d8d6db3fcddd8c58fb12ef17',
'consensus/core/src/errors/pruning.rs':'142f44c8a6c9db05ee78da7b0d93e3a09a23b8c40b41e824baca2bff235a3894'}
def stage(ref,dst):
 dst.mkdir(parents=True,exist_ok=True)
 g['stage'](ref,dst/'prior_gc')
 w['stage'](ref,dst/'prior_wide')
 src={}
 for k,v in PINS.items():
  b=(ref/k).read_bytes();assert sha(b)==v,k;src[k]=b.decode()
 build=src['consensus/src/processes/pruning_proof/build.rs'];val=src['consensus/src/processes/pruning_proof/validate.rs'];mod=src['consensus/src/processes/pruning_proof/mod.rs']
 data=(dst/'prior_gc'/'ghostdag_data.rs').read_text()
 old=data.index('impl GhostdagData {')+len('impl GhostdagData {')
 full=(ref/'consensus/src/model/stores/ghostdag.rs').read_text()
 data=data[:old]+'\n'+extract(full,'pub fn unordered_mergeset_without_selected_parent(')+'\n'+data[old:]
 u=(ref/'math/src/uint.rs').read_text()
 o={'ghostdag_data.rs':data,
 'protocol.rs':(dst/'prior_gc'/'protocol.rs').read_text(),'mergeset.rs':(dst/'prior_gc'/'mergeset.rs').read_text(),'ordering.rs':(dst/'prior_gc'/'ordering.rs').read_text(),'refs.rs':(dst/'prior_gc'/'refs.rs').read_text(),'reachability_trait.rs':(dst/'prior_gc'/'reachability_trait.rs').read_text(),'uint_selected.rs':(dst/'prior_wide'/'uint_selected.rs').read_text()+'\nimpl Uint192 {\n'+extract(u,'pub fn saturating_sub(')+'\n'+extract(u,'pub fn saturating_add(')+'\n}\n',
 'difficulty_selected.rs':'\n'.join(extract((ref/'consensus/src/processes/difficulty.rs').read_text(),x)for x in ['pub fn calc_work(','pub fn level_work(']),
 'topk.rs':src['utils/src/binary_heap.rs'],
 'vec.rs':src['utils/src/vec.rs'],
 'header_selected.rs':'impl Header{\n'+extract(src['consensus/core/src/header.rs'],'pub fn direct_parents(')+'\n}\n',
 'build_selected.rs':'#[derive(Clone)]\n'+extract(build,'struct LevelProofContext {')+'\n#[derive(Clone)]\n'+extract(build,'struct FutureIntersectRelations<')+'\n'+extract(build,'impl<T: RelationsStoreReader, U: ReachabilityService> FutureIntersectRelations<T, U>')+'\n'+extract(build,'impl<T: RelationsStoreReader, U: ReachabilityService> RelationsStoreReader for FutureIntersectRelations<T, U>')+'\n'+extract(build,'struct GhostdagStoreFactory {')+'\n'+extract(build,'impl GhostdagStoreFactory {')+'\n'+extract(build,'struct ReachabilityStoreFactory {')+'\n'+extract(build,'impl ReachabilityStoreFactory {')+'\nimpl PruningProofManager{\n'+'\n'.join(extract(build,x)for x in ['pub(crate) fn build_pruning_point_proof(','fn proof_from_descriptor(','fn calc_new_proof(','fn calc_level_proof_context(','fn count_future_size(','fn populate_level_proof_ghostdag_data(','fn reachable_parents_at_level'])+'\n}\n',
 'validate_selected.rs':'pub(super) '+extract(val,'struct ProofContext {')+'\n'+extract(val,"struct ProofLevelContext<'a> {")+'\n'+extract(val,"impl ProofLevelContext<'_> {")+'\n'+extract(val,'impl ProofContext {')+'\nimpl PruningProofManager{\n'+extract(val,'fn compare_proofs_inner(')+'\n}\n',
 'manager_selected.rs':extract(mod,'trait GhostdagReaderExt')+'\nimpl<T: GhostdagStoreReader> GhostdagReaderExt for T {}\nconst IMPORT_SCORE_LIMIT: u64 = u64::MAX / 2;\n'+extract(mod,'fn validate_header_scores(')+'\nimpl PruningProofManager {\n'+extract(mod,'fn check_header_direct_parents(')+'\n'+extract(mod,'fn estimate_proof_unique_size(')+'\n}\n',
 'descriptor.rs':'#[derive(Clone)]\n'+extract(src['consensus/src/model/stores/pruning.rs'],'pub struct PruningProofDescriptor {')+'\n'+extract(src['consensus/src/model/stores/pruning.rs'],'impl PruningProofDescriptor {'),
 'parents_selected.rs':'impl ParentsManager{\n'+extract(src['consensus/src/processes/parents_builder.rs'],'pub fn parents_at_level')+'\n}\n',
 }
 for f,t in o.items():(dst/f).write_text(t)
 (dst/'source-pins.json').write_text(json.dumps({'original_extension':PINS,'prior_ghostdag_pins':g['PINS'],'prior_wide_pins':w['PINS'],'staged':{k:sha(v.encode())for k,v in o.items()},'adaptations':'Exact original selected bodies and previously verified source stage. Original proof build and from-proof/MLS control flow unmodified; selected declarations serde derive omitted. Standard-library test adapters only.'},indent=2)+'\n')
if __name__=='__main__':
 a=ArgumentParser();a.add_argument('--stage',required=True,type=Path);a.add_argument('--reference',type=Path,default=H.parent.parent);x=a.parse_args();stage(x.reference,x.stage)
