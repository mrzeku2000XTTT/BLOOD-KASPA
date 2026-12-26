#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,runpy,argparse,re
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
ex=runpy.run_path(str(P/'contextual-rust-reference-differential/stage_reference.py'))['extract']
FS=['database/src/cache.rs','consensus/src/consensus/cache_policy_builder.rs','consensus/src/consensus/storage.rs','consensus/src/processes/ghostdag/ordering.rs','utils/src/mem_size.rs','consensus/core/src/config/constants.rs','consensus/core/src/config/mod.rs','consensus/core/src/errors/config.rs']
def stage(d,write):
 d.mkdir(parents=True,exist_ok=True);src={x:(R/x).read_text()for x in FS}
 c=src[FS[0]];b=src[FS[1]];m=src[FS[4]]
 # Original whole method bodies/import-independent types. Only adapter
 # dependency imports omitted, no rewritten builder or cache operations.
 # Rust compiler generic mock Any requires static key; add required bound
 # to test-only declarations rather than alter original method bodies.
 c=c[c.index('#[derive(Debug, Clone, Copy)]'):]
 c=c.replace('TKey: Clone + std::hash::Hash + Eq + Send + Sync,','TKey: Clone + std::hash::Hash + Eq + Send + Sync + \'static,')
 (d/'cache_selected.rs').write_text(c);(d/'builder_selected.rs').write_text(b[b.index('/// Adds stochastic noise'):])
 (d/'estimate.rs').write_text('#[derive(Debug,Clone,Copy)]\n'+ex(m,'pub enum MemMode')+'\n'+ex(m,'pub trait MemSizeEstimator'))
 s=src[FS[2]];st=ex(src[FS[3]],'pub struct SortableBlock')
 lines=['let scaled = |s| (s as f64 * scale_factor) as usize;','let block_window_budget = scaled(200_000_000);','let difficulty_window_bytes = params.difficulty_window_size * size_of::<SortableBlock>();','let median_window_bytes = params.past_median_time_window_size * size_of::<SortableBlock>();']
 assert all(x in s for x in lines)
 for key in ['difficulty_window_builder','median_window_builder']:
  start=s.index('let '+key+' =');end=s.index(';',start)+1;lines.append(s[start:end])
 assert 'const BASELINE_BLOCK_WINDOW_CACHE_SIZE: usize = 2_000;'in src[FS[5]]
 (d/'budget_selected.rs').write_text(st+'''
struct Params{difficulty_window_size:usize,past_median_time_window_size:usize}
struct Perf{block_window_cache_size:usize}
fn window_budget_reference(scale_factor:f64,preferred:usize,d:usize,p:usize)->(usize,usize,usize,usize,CachePolicy,CachePolicy){
 let params=Params{difficulty_window_size:d,past_median_time_window_size:p};
 let perf_params=Perf{block_window_cache_size:preferred};
'''+ '\n'.join(lines)+'''
 (block_window_budget,size_of::<SortableBlock>(),difficulty_window_bytes,median_window_bytes,difficulty_window_builder.build(),median_window_builder.build())
}
''')
 (d/'reference.rs').write_bytes((H/'reference.rs').read_bytes())
 r=dict(original={f:sha((R/f).read_bytes())for f in FS},staged={x.name:sha(x.read_bytes())for x in sorted(d.glob('*.rs'))},adapter='Original cache and builder bodies; only imports omitted and static key bound for adapter logging. Exact original window budget expressions. Mock random tape, std IndexMap semantics and memory weights. No actual RocksDB or RNG.')
 t=json.dumps(r,sort_keys=True,indent=2)+'\n'
 if write:(H/'RUST-SOURCE-PINS.json').write_text(t)
 else:assert t==(H/'RUST-SOURCE-PINS.json').read_text()
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--write',action='store_true');x=a.parse_args();stage(x.stage,x.write)
