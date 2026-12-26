#!/usr/bin/env python3
"""Exact original Rust contextual source extraction, std-only test adapters.
No upstream source modification. Each original source file hash is pinned.
"""
from pathlib import Path
import hashlib,json,runpy
from argparse import ArgumentParser
H=Path(__file__).resolve().parent;P=H.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
prev=P/'ghostdag-rust-reference-differential'/'stage_reference.py'
assert sha(prev.read_bytes())=='6d2ccf67ae43dcd3d2f9ff7bc9f3c025bb40ab0eb46c05c174a512e6250e5673'
extract=runpy.run_path(str(prev),run_name='prior_extract')['extract']
PINS={
'consensus/core/src/config/constants.rs':'e7994573e3cd7fa8e558ef12dd7366beb1a1ef2579a7093fe6666c793a5ea5e1',
'consensus/core/src/config/params.rs':'dde48b628f602de112eb999285901257347f74f7c3811caa8e8eb016e2ded233',
'consensus/core/src/config/genesis.rs':'5a2b4e7954eb3ab3fab018d3805ec881e370f666ec6c5c8f337e0458abe1a445',
'consensus/core/src/config/bps.rs':'83d237e2160d7ccb6d4400bc0cf32e4409ae67aef751559344bc533e2b625957',
'consensus/src/processes/difficulty.rs':'06119bc7d5e818f7be3ab207f4df5f5407e7e879e0e62af2dbcbd6a166a80c0d',
'consensus/src/processes/past_median_time.rs':'448e77fc7acc97138191d1e47b1053a6263d45abffe0ea77e2fad8e9a53e0798',
'consensus/src/processes/window.rs':'c6f5861d40cabc098cd91ab1e9cd63ed5710854aa311246588a5b6a8e53431dd',
'consensus/src/pipeline/virtual_processor/processor.rs':'dbee4f3fcb30c0ed9f4bc27db3c208f6233bf4493e8e7e51a4de7d069e22c5bb',
'consensus/src/processes/pruning.rs':'672951c18621b507617b7a5e68bdae2ee0d29962357d092b879236b34886bcf4',
'consensus/src/processes/block_depth.rs':'8431326df4e7e8974a19bbbf8caa78d720e4d6d0ec3aa79fe4525222709b8e8e',
'consensus/src/processes/ghostdag/ordering.rs':'8b6716afbaddd2becd1910e8d80108747daaa97970669cb50c22ff0fca0dc47f',
'consensus/src/model/stores/ghostdag.rs':'9d031f8e587fb7de2015b39ac694d30a6b0c7da0a2e6b5b74a28ce750d328bb4',
'consensus/src/model/stores/block_window_cache.rs':'51c915e876d16371e7c7921dc0822f6e87268143eddf6553aa1bf76923247471',
'math/src/lib.rs':'c1b80d0cd569e45f8f893b259f15f639f256c16d2672c2d00e8159eeabd5e26e',
'math/src/uint.rs':'0be4dd92fd174f587d00998c2cadda36728e24aa00db56862275eda0a938281d',
'consensus/pow/src/lib.rs':'5bd2384bf40b6fe087d66c7227179450a02d928cf480b5a4338c7fde79bb10bb'}
def stage(ref,dst):
 src={}
 for rel,pin in PINS.items():
  b=(ref/rel).read_bytes();assert sha(b)==pin,rel;src[rel]=b.decode()
 def find(suffix):return next(v for k,v in src.items()if k.endswith(suffix))
 # Selected original macro methods, exact body and parameter substitution
 # only. No serde, WASM, malachite or formatting not needed. Wide long
 # division, u64 division/multiplication, shift/add/sub and compact codec
 # are ORIGINAL Kaspa math algorithms, not semantic reimplementation.
 u=src['math/src/uint.rs'];m=src['math/src/lib.rs']
 consts=['pub const ZERO: Self = $name([0; $n_words]);','pub const MIN: Self = Self::ZERO;','pub const MAX: Self = $name([u64::MAX; $n_words]);','pub const BITS: u32 = $n_words * u64::BITS;','pub const BYTES: usize = $n_words * size_of::<u64>();','pub const LIMBS: usize = $n_words;']
 assert all(x in u for x in consts)
 methods=['pub fn from_u64(','pub fn as_u64(','pub fn is_zero(','pub fn bits(','pub fn overflowing_shl(','pub fn overflowing_shr(','pub fn overflowing_add(','pub fn overflowing_add_u64(','pub fn overflowing_sub(','pub fn overflowing_mul_u64(','pub fn carrying_mul_u64(','pub fn from_le_bytes(','pub fn from_be_bytes(','pub fn to_le_bytes(','pub fn to_be_bytes(','pub fn div_rem_u64(','pub fn div_rem(']
 impls=['impl PartialEq<u64> for $name','impl PartialOrd<u64> for $name','impl PartialOrd for $name','impl Ord for $name',
 'impl core::ops::Add<$name> for $name','impl core::ops::Add<u64> for $name','impl core::ops::Sub<$name> for $name',
 'impl core::ops::Mul<u64> for $name','impl core::ops::Div<$name> for $name','impl core::ops::Div<u64> for $name',
 'impl core::ops::Not for $name','impl core::ops::Shl<u32> for $name','impl core::ops::Shr<u32> for $name',
 'impl core::iter::Sum for $name','impl Default for $name','impl From<u64> for $name','impl core::fmt::Display for $name']
 body='#[derive(Copy,Clone,PartialEq,Eq,Hash,Debug)]\npub struct $name(pub [u64; $n_words]);\nimpl $name {\n'+'\n'.join(consts+[extract(u,x)for x in methods])+'\n}\n'+'\n'.join(extract(u,x)for x in impls)+'\n'
 ints='\n'.join(body.replace('$name',name).replace('$n_words',str(n)).replace('$crate::','crate::')for name,n in [('Uint192',3),('Uint256',4),('Uint320',5)])
 ints+='\n'+'\n'.join(extract(m,x)for x in ['impl Uint256 {','impl From<Uint256> for Uint320','impl TryFrom<Uint320> for Uint256','impl TryFrom<Uint256> for Uint192'])
 o={'uint_selected.rs':ints,'past_median_time.rs':src['consensus/src/processes/past_median_time.rs'],'block_depth.rs':src['consensus/src/processes/block_depth.rs']}
 d=src['consensus/src/processes/difficulty.rs']
 ext=extract(d,'trait DifficultyManagerExtension {')
 ext_sel=['fn headers_store(&self) -> &dyn HeaderStoreReader;','fn internal_calc_daa_score(','fn get_difficulty_blocks(','fn check_min_difficulty_window_size(']
 assert ext_sel[0] in ext
 o['difficulty_selected.rs']='trait DifficultyManagerExtension{\n'+ext_sel[0]+'\n'+'\n'.join(extract(ext,x)for x in ext_sel[1:])+'\n}\n#[derive(Clone)]\n'+extract(d,'pub struct SampledDifficultyManager<')+'\nimpl<T: HeaderStoreReader, U: GhostdagStoreReader> SampledDifficultyManager<T,U> {\n'+'\n'.join(extract(d,x)for x in ['pub fn new(','pub fn difficulty_full_window_size(','pub fn lowest_daa_blue_score(','pub fn calc_daa_score(','pub fn calc_daa_score_and_mergeset_non_daa_blocks(','pub fn calculate_difficulty_bits('])+'\n}\n'+extract(d,'impl<T: HeaderStoreReader, U: GhostdagStoreReader> DifficultyManagerExtension for SampledDifficultyManager<T, U>')+'\n'+'\n'.join(extract(d,x)for x in ['pub fn calc_work(','pub fn level_work(','struct DifficultyBlock {','impl PartialEq for DifficultyBlock','impl PartialOrd for DifficultyBlock','impl Ord for DifficultyBlock'])
 # DifficultyBlock Eq derive immediately before original struct, add it.
 o['difficulty_selected.rs']=o['difficulty_selected.rs'].replace('struct DifficultyBlock {','#[derive(Eq)]\nstruct DifficultyBlock {')
 q=src['consensus/src/processes/ghostdag/ordering.rs']
 o['ordering_selected.rs']='#[derive(Eq,Clone)]\n'+extract(q,'pub struct SortableBlock')+'\n'+'\n'.join(extract(q,x)for x in ['impl SortableBlock','impl PartialEq for SortableBlock','impl PartialOrd for SortableBlock','impl Ord for SortableBlock'])
 g=src['consensus/src/model/stores/ghostdag.rs'];impl=extract(g,'impl GhostdagData {')
 o['ghostdag_selected.rs']='#[derive(Clone,Default)]\n'+extract(g,'pub struct GhostdagData {')+'\n#[derive(Clone,Copy)]\n'+extract(g,'pub struct CompactGhostdagData {')+'\nimpl GhostdagData{\n'+'\n'.join(extract(impl,x)for x in ['pub fn mergeset_size(','pub fn descending_mergeset_without_selected_parent','pub fn unordered_mergeset('])+'\n}\n'
 w=src['consensus/src/processes/window.rs']
 # Original whole build_block_window including real cache-hit/miss,
 # origin/genesis handling, original sampled iterator and bounded heap.
 o['window_selected.rs']='#[derive(Clone,Copy)]\n'+extract(w,'pub enum WindowType')+'\n'+extract(w,'pub struct DaaWindow {')+'\n'+extract(w,'impl DaaWindow')+'\n'+extract(w,'enum SampledBlock')+'\n'+extract(w,'pub struct SampledWindowManager<')+'\nimpl<T: GhostdagStoreReader,U: BlockWindowCacheReader+BlockWindowCacheWriter,V: HeaderStoreReader,W: DaaStoreReader> SampledWindowManager<T,U,V,W>{\n'+'\n'.join(extract(w,x)for x in ['pub fn new(\n        genesis: &GenesisBlock','fn build_block_window(','fn push_mergeset(','fn try_init_from_cache(','fn try_merge_with_selected_parent_cache(','fn sampled_mergeset_iterator','fn block_window(&self, ghostdag_data: &GhostdagData, window_type: WindowType) -> Result<Arc<BlockWindowHeap>, RuleError> {','fn block_daa_window(&self, ghostdag_data: &GhostdagData) -> Result<DaaWindow, RuleError> {','fn calc_past_median_time(&self, ghostdag_data: &GhostdagData) -> Result<(u64, Arc<BlockWindowHeap>), RuleError> {','fn window_size(&self, _ghostdag_data: &GhostdagData, window_type: WindowType) -> usize {','fn sample_rate(&self, _ghostdag_data: &GhostdagData, window_type: WindowType) -> u64 {'])+'\n}\n'+extract(w,'struct BoundedSizeBlockHeap {')+'\n'+extract(w,'impl BoundedSizeBlockHeap')
 # wrapper uses extracted private methods from same module; expose through
 # regular local wrapper methods, not changes to original method bodies.
 c=src['consensus/src/model/stores/block_window_cache.rs']
 o['heap_selected.rs']='#[derive(Clone,Default)]\n'+extract(c,'pub struct BlockWindowHeap {')+'\n'+extract(c,'impl BlockWindowHeap')+'\n'+extract(c,'impl Deref for BlockWindowHeap')+'\n'+extract(c,'impl DerefMut for BlockWindowHeap')+'\n'+extract(c,'pub trait BlockWindowCacheReader')+'\n'+extract(c,'impl<U: BlockWindowCacheReader> BlockWindowCacheReader for Option<&Arc<U>>')+'\n'+extract(c,'pub trait BlockWindowCacheWriter')
 p=src['consensus/src/processes/pruning.rs']
 o['pruning_selected.rs']=extract(p,'pub struct PruningPointReply {')+'\nimpl PruningReference{\n'+'\n'.join(extract(p,x)for x in ['pub fn expected_header_pruning_point(','pub fn is_pruning_sample(','pub fn next_pruning_points(','fn finality_score(','fn is_pruning_point_in_pruning_depth(','pub fn is_valid_pruning_point(','pub fn pruning_points_on_path_to_syncer_sink(','pub fn are_pruning_points_in_valid_chain('])+'\n}\n'
 o['pow_level.rs']=extract(src['consensus/pow/src/lib.rs'],'pub fn calc_level_from_pow(')
 o['virtual_finality_ref.rs'] = 'impl VirtualFinality<\'_>{\n'+extract(src['consensus/src/pipeline/virtual_processor/processor.rs'],'pub(crate) fn virtual_finality_point(')+'\n}\n'
 dst.mkdir(parents=True,exist_ok=True)
 for f,x in o.items():(dst/f).write_text(x)
 (dst/'source-pins.json').write_text(json.dumps({'original':PINS,'staged':{f:sha(x.encode())for f,x in o.items()},'adaptation':'Exact selected method bodies; macro arithmetic instantiated at 192/256/320 bits with only macro identifier replacement; omitted dependency-heavy unrelated functions; exact PMT/depth files; no upstream body edits.'},indent=2)+'\n')
 return dst/'source-pins.json'
if __name__=='__main__':
 a=ArgumentParser();a.add_argument('--reference',type=Path,default=H.parent.parent);a.add_argument('--stage',type=Path,required=True);x=a.parse_args();print(stage(x.reference,x.stage))
