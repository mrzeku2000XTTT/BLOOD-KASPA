#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,runpy,argparse
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def stage(dst,write):
 prev=P/'contextual-rust-reference-differential';r=runpy.run_path(str(prev/'stage_reference.py'),run_name='prior_ref');r['stage'](R,dst);ex=r['extract']
 d=(R/'consensus/src/processes/difficulty.rs').read_text();q=dst/'difficulty_selected.rs';t=q.read_text()
 t=t.replace('trait DifficultyManagerExtension{','trait DifficultyManagerExtension{\n'+ex(d,'fn internal_estimate_network_hashes_per_second(')+'\n',1)
 q.write_text(t+'\nimpl<T: HeaderStoreReader,U:GhostdagStoreReader> SampledDifficultyManager<T,U>{\n'+ex(d,'pub fn estimate_network_hashes_per_second(')+'\n}\n')
 ref=(prev/'reference.rs').read_text().split('fn main(){',1)[0]
 # Use original VaryingWindow method, previously staged in the prior
 # exact extraction; sibling wrappers merely expose visibility.
 key='   pub fn run_row('
 ref=ref.replace(key,'   pub fn varying_reference(&self,g:&GhostdagData,n:usize)->Result<Arc<BlockWindowHeap>,RuleError>{self.block_window(g, WindowType::VaryingWindow(n))}\n   pub fn hashrate_reference(&self,w:&BlockWindowHeap)->DifficultyResult<u64>{self.difficulty_manager.estimate_network_hashes_per_second(w)}\n'+key,1)
 tail=(H/'reference_tail.rs').read_text().replace('wm.block_window(&gd,processes::window::WindowType::VaryingWindow(cap as usize))','wm.varying_reference(&gd,cap as usize)')
 (dst/'reference.rs').write_text(ref+tail)
 rpc=R/'rpc/service/src/service.rs';api=R/'rpc/core/src/api/rpc.rs';s=ex(rpc.read_text(),'async fn estimate_network_hashes_per_second_call(')
 guard=s[s.index('        if !self.config.unsafe_rpc'):s.index('        Ok(EstimateNetworkHashesPerSecondResponse')]
 # exact original guard and normalization, with dependency name alias only.
 const=next(l for l in api.read_text().splitlines()if l.startswith('pub const MAX_SAFE_WINDOW_SIZE:'))
 assert const=='pub const MAX_SAFE_WINDOW_SIZE: u32 = 10_000;'
 guard=guard.replace('kaspa_hashes::HASH_SIZE','32').replace('kaspa_hashes::Hash::from_bytes([0xff; 32])','Hash([0xff; 32])')
 (dst/'rpc_selected.rs').write_text(const+'\nimpl RpcGate{fn bounds_reference(&self,request:Request)->Result<Option<Hash>,RpcError>{\n'+guard+'Ok(start_hash)\n}}\n')
 rec=dict(prior_original=json.loads((dst/'source-pins.json').read_text()),prior_ref_sha256=sha((prev/'reference.rs').read_bytes()),prior_stage_sha256=sha((prev/'stage_reference.py').read_bytes()),additional_original={str(p.relative_to(R)):sha(p.read_bytes())for p in [rpc,api,R/'consensus/core/src/errors/difficulty.rs']},staged={p.name:sha(p.read_bytes())for p in sorted(dst.glob('*.rs'))})
 v=json.dumps(rec,sort_keys=True,indent=2)+'\n'
 if write:(H/'RUST-SOURCE-PINS.json').write_text(v)
 else:assert v==(H/'RUST-SOURCE-PINS.json').read_text()
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--write',action='store_true');x=a.parse_args();stage(x.stage,x.write)
