#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,runpy,argparse
H=Path(__file__).resolve().parent;P=H.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
Q=P/'trusted-cover-rust-reference-differential'
assert sha((Q/'stage_reference.py').read_bytes())=='b4944a006f29015e1bfe92e1327ee43a06b7054c3dc20652eb738224d824066d'
assert sha((Q/'trusted_reference.rs').read_bytes())=='8c29b5e27d9439777ae3d4e295c8c609d1a2a5a278feb6708701d9a2d290d40f'
prev=runpy.run_path(str(Q/'stage_reference.py'),run_name='prior_trusted_stage');extract=prev['extract']
PINS={'consensus/src/processes/pruning_proof/apply.rs':'f37466ddc447d27c9d8cad759af156a4e5ddb4597d436c41ee8a168d26f04ebb',
'protocol/p2p/src/convert/model/trusted.rs':'1e6b2e5e3362190fa8485f889105c6f15a0a79a2ba1cb2851774a820e1efca60',
'consensus/core/src/trusted.rs':'918e6430ad8931ba383910a31b9213dbf1596ad0c2543eaa5a2787261365b157',
'consensus/src/model/stores/ghostdag.rs':'9d031f8e587fb7de2015b39ac694d30a6b0c7da0a2e6b5b74a28ce750d328bb4'}
def stage(ref,dst):
 dst.mkdir(parents=True,exist_ok=True);prev['stage'](ref,dst)
 a={}
 for k,v in PINS.items():b=(ref/k).read_bytes();assert sha(b)==v,k;a[k]=b.decode()
 app=a['consensus/src/processes/pruning_proof/apply.rs'];link=a['protocol/p2p/src/convert/model/trusted.rs'];tr=a['consensus/core/src/trusted.rs'];g=a['consensus/src/model/stores/ghostdag.rs']
 o={'apply_selected.rs':'impl ApplyReference{\n'+extract((ref/'consensus/src/processes/pruning_proof/mod.rs').read_text(),'fn check_header_direct_parents(')+'\n'+extract((ref/'consensus/src/processes/pruning_proof/mod.rs').read_text(),'fn estimate_proof_unique_size(')+'\n'+'\n'.join(extract(app,k)for k in ['pub fn apply_proof(','pub fn populate_reachability_and_headers(','fn verify_and_build_chain_segment_map('])+'\n}\n',
 'link_selected.rs':extract(link,'pub struct TrustedDataPackage {')+'\n'+extract(link,'impl TrustedDataPackage {')+'\n'+extract(link,'pub struct TrustedDataEntry {')+'\n'+extract(link,'impl TrustedDataEntry {')+'\n#[derive(Clone)]\n'+extract(tr,'pub struct TrustedBlock {')+'\n'+extract(tr,'impl TrustedBlock {')+'\n'+extract(g,'impl From<ExternalGhostdagData> for GhostdagData {')}
 for n,s in o.items():(dst/n).write_text(s)
 # Prior actual trusted cover stage is the semantic adapter and source
 # for actual complete archive metadata. New changes below only apply
 # to its generated test adapter prefix, not original selected bodies.
 s=(dst/'reference.rs').read_text().split('fn main(){',1)[0]
 s=s.replace('pub trait Itertools:Iterator+Sized{','''pub trait Itertools:Iterator+Sized{
 fn tuple_combinations(self)->std::vec::IntoIter<(Self::Item,Self::Item)> where Self::Item:Clone{
  let a:Vec<_>=self.collect();let mut p=vec![];for i in 0..a.len(){for j in i+1..a.len(){p.push((a[i].clone(),a[j].clone()))}}p.into_iter()
 }
''')
 s=s.replace('fn write(&self)->std::sync::RwLockWriteGuard<\'_ ,T>', 'fn write(&self)->std::sync::RwLockWriteGuard<\'_ ,T>') # no body change
 mark="fn write(&self)->std::sync::RwLockWriteGuard<'_,T>{self.0.write().unwrap()}"
 assert mark in s;s=s.replace(mark,mark+"\n fn upgradable_read(&self)->std::sync::RwLockWriteGuard<'_,T>{self.0.write().unwrap()}")
 mark='pub(crate) fn hint_virtual_selected_parent(_:&mut DbReachabilityStore,_:Hash)->Result<()>{Ok(())}'
 assert mark in s;s=s.replace(mark,mark+'\n  pub(crate) fn is_dag_ancestor_of(s:&DbReachabilityStore,a:Hash,b:Hash)->Result<bool>{s.ancestor(a,b)}')
 s=s.replace('struct RelationData{parents:BlockHashMap<BlockHashes>,children:BlockHashMap<ReadLock<BlockHashSet>>}','struct RelationData{parents:BlockHashMap<BlockHashes>,children:BlockHashMap<ReadLock<BlockHashSet>>,inserted:Vec<Hash>}')
 s=s.replace('RelationData{parents:HashMap::new(),children:HashMap::new()}','RelationData{parents:HashMap::new(),children:HashMap::new(),inserted:vec![]}')
 s=s.replace('s.parents.insert(h,parents);Ok(())','s.parents.insert(h,parents);s.inserted.push(h);Ok(())')
 mark='PruningImportRuleError(RuleError),'
 assert mark in s;s=s.replace(mark,mark+'\n PruningPointAnticoneMissingBody(Hash),TrustedBlockInPruningPointFuture(Hash,Hash),MissingPruningPointChainSegment(Hash),UnexpectedPruningPointChainSegmentBlock(Hash),TrustedBlockSelectedParentMissing(Hash,Hash),PruningProofNonTopologicalParent(Hash,Hash),')
 (dst/'reference.rs').write_text(s+(H/'apply_reference.rs').read_text())
 pins=dict(original_extension=PINS,prior_trusted_stage_sha256=sha((Q/'stage_reference.py').read_bytes()),prior_trusted_adapter_sha256=sha((Q/'trusted_reference.rs').read_bytes()),staged={x.name:sha(x.read_bytes())for x in sorted(dst.glob('*.rs'))})
 (dst/'apply-source-pins.json').write_text(json.dumps(pins,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);a.add_argument('--reference',default=P.parent,type=Path);x=a.parse_args();stage(x.reference,x.stage)
