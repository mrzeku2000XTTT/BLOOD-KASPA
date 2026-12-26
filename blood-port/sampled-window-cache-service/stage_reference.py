#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,runpy,argparse
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def stage(dst,write):
 prev=P/'contextual-rust-reference-differential';r=runpy.run_path(str(prev/'stage_reference.py'),run_name='prior');r['stage'](R,dst);ex=r['extract']
 w=R/'consensus/src/processes/window.rs';q=dst/'window_selected.rs'
 t=q.read_text()+'\nimpl<T:GhostdagStoreReader,U:BlockWindowCacheReader+BlockWindowCacheWriter,V:HeaderStoreReader,W:DaaStoreReader> SampledWindowManager<T,U,V,W>{\n'+ex(w.read_text(),'fn calc_past_median_time_for_known_hash(&self, hash: Hash) -> Result<u64, RuleError> {')+'\n}\n';q.write_text(t)
 c=R/'consensus/src/model/stores/block_window_cache.rs';ct=c.read_text();body='impl Cache{'+ex(ct,'pub fn contains_key(')+'\n'+ex(ct,'pub fn remove(')+'\n}\n'+ex(ct,'impl BlockWindowCacheReader for BlockWindowCacheStore').replace('BlockWindowCacheStore','Cache')+'\n'+ex(ct,'impl BlockWindowCacheWriter for BlockWindowCacheStore').replace('BlockWindowCacheStore','Cache')
 (dst/'cache_wrapper.rs').write_text(body)
 p=R/'consensus/src/pipeline/virtual_processor/processor.rs';sink=ex(p.read_text(),'fn cache_sink_windows(')
 ref=(prev/'reference.rs').read_text().split('fn main(){',1)[0]
 left=ref.index('#[derive(Clone)]struct Cache(');right=ref.index('type WM=',left)
 ref=ref[:left]+(H/'ref_cache.rs').read_text()+'\n'+ref[right:]
 # Expose exact original methods to adapter. Actual original sink caller
 # uses same concrete service and same banks; no virtual processing state.
 pos=ref.index('   pub fn run_row(')
 mod='''   pub fn query_exact(&self,g:&GhostdagData,k:u64)->(Arc<BlockWindowHeap>,u64,BlockHashSet){
 if k==0{let d=self.block_daa_window(g).unwrap();let b=self.difficulty_manager.calculate_difficulty_bits(&d.window,g);(d.window,b as u64,d.mergeset_non_daa)}else{let (p,w)=self.calc_past_median_time(g).unwrap();(w,p,HashSet::new())}}
   pub fn known_exact(&self,h:Hash)->u64{self.calc_past_median_time_for_known_hash(h).unwrap()}
   pub fn sink_exact(&self,a:Hash,b:Hash,g:&impl Deref<Target=Arc<GhostdagData>>){
    SinkAdapter{block_window_cache_for_difficulty:&self.block_window_cache_for_difficulty,block_window_cache_for_past_median_time:&self.block_window_cache_for_past_median_time,window_manager:self}.cache_sink_windows(a,b,g)
   }
'''
 # Contains-key is original wrapper-only, not generic trait. add method
 # sink_exact to concrete wrapper (rather than generic trait).
 mod=mod[:mod.index('   pub fn sink_exact')]
 ref=ref[:pos]+mod+ref[pos:]
 marker='}\nuse processes::{ghostdag::ordering::SortableBlock'
 add=''' impl SampledWindowManager<Store,Cache,Store,Store>{
 pub fn sink_exact(&self,a:Hash,b:Hash,g:&impl Deref<Target=Arc<GhostdagData>>){
  SinkAdapter{block_window_cache_for_difficulty:&self.block_window_cache_for_difficulty,block_window_cache_for_past_median_time:&self.block_window_cache_for_past_median_time,window_manager:self}.cache_sink_windows(a,b,g)
 }
 }
 struct SinkAdapter<'a>{block_window_cache_for_difficulty:&'a Cache,block_window_cache_for_past_median_time:&'a Cache,window_manager:&'a SampledWindowManager<Store,Cache,Store,Store>}
 impl SinkAdapter<'_>{'''+sink+'''\n }\n'''
 # Important: insert before closing outer module but *inside window module*.
 needle=' }\n}\nuse processes::{ghostdag::ordering::SortableBlock'
 assert needle in ref
 ref=ref.replace(needle,add+needle,1)
 (dst/'reference.rs').write_text(ref+(H/'ref_tail.rs').read_text())
 rec=dict(prior_original=json.loads((dst/'source-pins.json').read_text()),prior_ref_sha256=sha((prev/'reference.rs').read_bytes()),prior_stage_sha256=sha((prev/'stage_reference.py').read_bytes()),additional_original={str(x.relative_to(R)):sha(x.read_bytes())for x in [p,w,c,R/'consensus/src/pipeline/header_processor/processor.rs',R/'consensus/src/pipeline/pruning_processor/processor.rs']},staged={f.name:sha(f.read_bytes())for f in sorted(dst.glob('*.rs'))})
 t=json.dumps(rec,sort_keys=True,indent=2)+'\n'
 if write:(H/'RUST-SOURCE-PINS.json').write_text(t)
 else:assert t==(H/'RUST-SOURCE-PINS.json').read_text()
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--write',action='store_true');x=a.parse_args();stage(x.stage,x.write)
