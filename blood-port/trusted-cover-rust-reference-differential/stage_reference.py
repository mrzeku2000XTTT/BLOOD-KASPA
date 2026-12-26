#!/usr/bin/env python3
"""Compile selected original trusted-data construction on known archive."""
from pathlib import Path
import hashlib,json,runpy,argparse
H=Path(__file__).resolve().parent;P=H.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
Q=P/'pruning-proof-rust-reference-differential';W=P/'contextual-rust-reference-differential'
assert sha((Q/'stage_reference.py').read_bytes())=='ced71b39283b86bbd6a0abd1d900666ed78c51a548e652ef9c0883eb2a73e3dd'
assert sha((Q/'reference.rs').read_bytes())=='56a6c4e397ccdf88d3ebbedd02092d2ad4436ee5e409b2a0390a7259de8f6d23'
assert sha((W/'stage_reference.py').read_bytes())=='bd22711394cb010dd21278a58761ec7f24e31410d8bcd66d8e23d739fb63f799'
prev=runpy.run_path(str(Q/'stage_reference.py'),run_name='prior_prune_stage')
window=runpy.run_path(str(W/'stage_reference.py'),run_name='prior_window_stage')
extract=prev['extract']
PINS={
'consensus/src/processes/traversal_manager.rs':'f7aa688f5e1dfe13200656849754dfbf05dd4c5fe5502b9f78acf84fe61f21ae',
'consensus/src/model/services/seq_commit_accessor.rs':'2dd18ece15612dccc14ac6124c9e73811d9d2b17f5fa2c446081d43170ffe2d9',
'consensus/core/src/trusted.rs':'918e6430ad8931ba383910a31b9213dbf1596ad0c2543eaa5a2787261365b157',
'consensus/core/src/pruning.rs':'a446bdd2e29cc90132cb22b6eaae262e6b1653e1d2add0519b1617a1772de64f'}
def stage(ref,dst):
 dst.mkdir(parents=True,exist_ok=True);prev['stage'](ref,dst);window['stage'](ref,dst/'prior_window')
 a={}
 for k,v in PINS.items():b=(ref/k).read_bytes();assert sha(b)==v,k;a[k]=b.decode()
 mod=(ref/'consensus/src/processes/pruning_proof/mod.rs').read_text()
 w=(ref/'consensus/src/processes/window.rs').read_text()
 g=(ref/'consensus/src/model/stores/ghostdag.rs').read_text()
 reach=(ref/'consensus/src/model/services/reachability.rs').read_text()
 tr=a['consensus/src/processes/traversal_manager.rs'];t=a['consensus/core/src/trusted.rs'];pr=a['consensus/core/src/pruning.rs']
 wd=dst/'prior_window'
 for n in ['heap_selected.rs','past_median_time.rs','difficulty_selected.rs']:(dst/n).write_bytes((wd/n).read_bytes())
 win=(wd/'window_selected.rs').read_text()
 # Only visibility of three methods widened to the adjacent test
 # adapter; exact original bodies and generic types unchanged.
 marker='\nimpl<T: GhostdagStoreReader,U: BlockWindowCacheReader+BlockWindowCacheWriter,V: HeaderStoreReader,W: DaaStoreReader> SampledWindowManager<T,U,V,W>{'
 assert marker in win
 win=win.replace(marker,marker+'\npub(crate) '+extract(w,'fn consecutive_cover_for_window(&self, mut ghostdag:')+'\n')
 win=win.replace('\nfn block_window(&self, ghostdag_data:', '\npub(crate) fn block_window(&self, ghostdag_data:')
 win=win.replace('\nfn calc_past_median_time(&self, ghostdag_data:', '\npub(crate) fn calc_past_median_time(&self, ghostdag_data:')
 (dst/'window_selected.rs').write_text(win)
 data=(dst/'ghostdag_data.rs').read_text();mark='impl GhostdagData {';assert mark in data
 data=data.replace(mark,mark+'\n'+extract(g,'pub fn unordered_mergeset(')+'\n'+extract(g,'pub fn descending_mergeset_without_selected_parent')+'\n',1)
 (dst/'ghostdag_data.rs').write_text(data)
 o={'trusted_selected.rs':
  '#[derive(Clone,Debug)]\n'+extract(t,'pub struct ExternalGhostdagData {')+'\n'+extract(t,'pub struct TrustedHeader {')+'\n'+extract(t,'pub struct TrustedGhostdagData {')+'\n'+extract(pr,'pub struct PruningPointTrustedData {')+'\n'+extract(g,'impl From<&GhostdagData> for ExternalGhostdagData {')+'\nimpl TrustedReference{\n'+extract(mod,'pub(crate) fn get_ghostdag_chain_k_depth(')+'\n'+extract(mod,'pub(crate) fn calculate_pruning_point_anticone_and_trusted_data(')+'\n}\n',
  'traversal_selected.rs':'impl Traversal{\n'+extract(tr,'pub fn anticone(')+'\n'+extract(tr,'fn antipast_traversal(')+'\n}\n',
  'backward_selected.rs':extract(reach,'struct BackwardChainIterator<')+'\n'+extract(reach,'impl<T: ReachabilityStoreReader + ?Sized> BackwardChainIterator<T>')+'\n'+extract(reach,'impl<T: ReachabilityStoreReader + ?Sized> Iterator for BackwardChainIterator<T>')+'\nimpl MTReachabilityService<DbReachabilityStore>{\n'+extract(reach,'pub fn default_backward_chain_iterator(')+'\n}\n',
  'seq_threshold.rs':extract(a['consensus/src/model/services/seq_commit_accessor.rs'],'pub fn seq_commit_within_threshold(')}
 for name,s in o.items():(dst/name).write_text(s)
 # Test adapter only modifications to prior prefix, not upstream bodies.
 prefix=(Q/'reference.rs').read_text().split('fn main(){',1)[0]
 # Reuse exact previous test-only iterator/lazy adapters needed by
 # sampled difficulty/window methods.
 wr=(W/'reference.rs').read_text();assert sha(wr.encode())=='e11bf8925672e814090f1bf3b3ad5bc30aa9e445f55976ddf686041c1bc55621'
 helpers=wr[wr.index('pub enum EitherOrBoth'):wr.index('pub trait Itertools:Iterator+Sized')]
 methods=wr[wr.index(' fn position_minmax'):wr.index('impl<I:Iterator> Itertools for I')].rstrip()
 assert methods.endswith('}');methods=methods[:-1]
 prefix=prefix.replace('pub trait Itertools:Iterator+Sized{',helpers+'pub trait Itertools:Iterator+Sized{\n'+methods)
 lazy=wr[wr.index('struct Lazy<T,F:FnOnce()->T>'):wr.index('#[derive(Debug,Clone,Copy)]pub struct StoreError;')]
 prefix=prefix.replace('// Original database interfaces',lazy+'\n// Original database interfaces')
 prefix=prefix.replace('pub mod ghostdag{use super::*;pub use crate::{KType,HashKTypeMap};','pub mod ghostdag{use super::*;use crate::EitherOrBoth::{Both,Left,Right};use crate::processes::ghostdag::ordering::SortableBlock;pub use crate::{KType,HashKTypeMap};')
 prefix=prefix.replace('cmp::{Ordering,Reverse,max},','cmp::{Ordering,Reverse,max},cell::{OnceCell,RefCell},iter::once,')
 prefix=prefix.replace('pub daa_score:u64,pub bits:u32,','pub daa_score:u64,pub timestamp:u64,pub bits:u32,')
 prefix=prefix.replace('pub mod headers{use super::*;pub trait HeaderStoreReader{fn get_bits(&self,h:Hash)->Result<u32,StoreError>;}}','''pub mod headers{use super::*;
  #[derive(Clone,Copy)]pub struct CompactHeaderData{pub timestamp:u64,pub bits:u32,pub blue_score:u64}
  pub trait HeaderStoreReader{
   fn get_bits(&self,h:Hash)->Result<u32,StoreError>;fn get_compact_header_data(&self,h:Hash)->Result<CompactHeaderData,StoreError>;
   fn get_daa_score(&self,h:Hash)->Result<u64,StoreError>;fn get_timestamp(&self,h:Hash)->Result<u64,StoreError>;fn get_blue_score(&self,h:Hash)->Result<u64,StoreError>;
  }
 }''')
 prefix=prefix.replace('impl HeaderStoreReader for DbHeadersStore{fn get_bits(&self,h:Hash)->Result<u32,StoreError>{Ok(self.get_header(h)?.bits)}}','''impl HeaderStoreReader for DbHeadersStore{
 fn get_bits(&self,h:Hash)->Result<u32,StoreError>{Ok(self.get_header(h)?.bits)}
 fn get_compact_header_data(&self,h:Hash)->Result<model::stores::headers::CompactHeaderData,StoreError>{let q=self.get_header(h)?;Ok(model::stores::headers::CompactHeaderData{timestamp:q.timestamp,bits:q.bits,blue_score:q.blue_score})}
 fn get_daa_score(&self,h:Hash)->Result<u64,StoreError>{Ok(self.get_header(h)?.daa_score)}
 fn get_timestamp(&self,h:Hash)->Result<u64,StoreError>{Ok(self.get_header(h)?.timestamp)}
 fn get_blue_score(&self,h:Hash)->Result<u64,StoreError>{Ok(self.get_header(h)?.blue_score)}
}''')
 # Additional exact original window methods compiled in a test-only module.
 prefix=prefix.replace('pub mod difficulty{use super::super::*;include!("difficulty_selected.rs");}', '''pub mod difficulty{use super::super::*;use crate::{BlockWindowHeap};use model::stores::ghostdag::{GhostdagStoreReader,GhostdagData};use model::stores::headers::HeaderStoreReader;use processes::ghostdag::ordering::SortableBlock;include!("difficulty_selected.rs");}
 pub mod past_median_time{include!("past_median_time.rs");}''')
 # Previous header store local inherent compact getter used by original manager.
 prefix=prefix.replace('fn get_blue_score(&self,h:Hash)->StoreResult<u64>{Ok(self.get_header(h)?.blue_score)}','fn get_blue_score(&self,h:Hash)->StoreResult<u64>{Ok(self.get_header(h)?.blue_score)}\n fn get_compact_header_data(&self,h:Hash)->StoreResult<model::stores::headers::CompactHeaderData>{HeaderStoreReader::get_compact_header_data(self,h)}')
 # Previous Stage old Pruning manager also compiles but does not run. Type
 # alias in PMT original file points to our additional module below.
 prefix=prefix.replace('#![feature(let_chains)]','#![feature(let_chains,unsigned_is_multiple_of)]')
 prefix=prefix.replace('#[derive(Debug)]enum RuleError{OriginParent,TooManyParents(usize,usize)}','#[derive(Debug,Eq,PartialEq)]pub enum RuleError{OriginParent,TooManyParents(usize,usize),InsufficientDaaWindowSize(usize)}')
 prefix=prefix.replace('pub struct RwLock<T>(StdLock<T>);impl<T> RwLock<T>{\n fn new(x:T)->Self{Self(StdLock::new(x))}','pub struct RwLock<T:?Sized>(StdLock<T>);impl<T> RwLock<T>{\n fn new(x:T)->Self{Self(StdLock::new(x))}\n}\nimpl<T:?Sized> RwLock<T>{')
 prefix=prefix.replace('pub struct MTReachabilityService<T>{store:Arc<RwLock<T>>}','pub struct MTReachabilityService<T>{pub(crate) store:Arc<RwLock<T>>}')
 prefix=prefix.replace('pub mod stores{\n  use super::super::*;','pub mod stores{\n  use super::super::*;\n  pub mod block_window_cache{pub use crate::BlockWindowHeap;}')
 # Original exact stage predecessor includes current actual reference
 # method definitions; add only adapter source and selected extras.
 (dst/'reference.rs').write_text(prefix+(H/'trusted_reference.rs').read_text())
 pins=dict(original_extension=PINS,previous_pruning_stage=sha((Q/'stage_reference.py').read_bytes()),previous_pruning_adapter=sha((Q/'reference.rs').read_bytes()),previous_window_stage=sha((W/'stage_reference.py').read_bytes()),
  staged={x.name:sha(x.read_bytes())for x in sorted(dst.glob('*.rs'))})
 (dst/'trusted-source-pins.json').write_text(json.dumps(pins,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);a.add_argument('--reference',default=P.parent,type=Path);x=a.parse_args();stage(x.reference,x.stage)
