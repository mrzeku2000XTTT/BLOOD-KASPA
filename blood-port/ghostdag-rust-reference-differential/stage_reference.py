#!/usr/bin/env python3
"""Stage exact pinned original Rust method bodies, no Cargo or fetched crates.
Only test-relevant original source copied/extracted. Adapters in reference.rs.
"""
from pathlib import Path
import re,hashlib,json,sys
from argparse import ArgumentParser
H=Path(__file__).resolve().parent
PINS={
'consensus/src/processes/ghostdag/protocol.rs':'dbfd1297d2f10daa35b200ad1fe579acd7b9ecb93498f0e422c1dd0ac4e6a16a',
'consensus/src/processes/ghostdag/mergeset.rs':'6941d3147bfd93f170e3da8e4aa0d12ada048482e609e325f5ab7c2b38314173',
'consensus/src/processes/ghostdag/ordering.rs':'8b6716afbaddd2becd1910e8d80108747daaa97970669cb50c22ff0fca0dc47f',
'consensus/src/model/stores/ghostdag.rs':'9d031f8e587fb7de2015b39ac694d30a6b0c7da0a2e6b5b74a28ce750d328bb4',
'consensus/src/processes/block_depth.rs':'8431326df4e7e8974a19bbbf8caa78d720e4d6d0ec3aa79fe4525222709b8e8e',
'consensus/src/pipeline/virtual_processor/processor.rs':'dbee4f3fcb30c0ed9f4bc27db3c208f6233bf4493e8e7e51a4de7d069e22c5bb',
'utils/src/refs.rs':'20e758c70ca90498e56409e1a7277be7138e2ed1e96f7b6f1e2dbdfadcd35895',
'consensus/core/src/blockhash.rs':'5da383868cccf60c7717493e9a09aca4c30c24b0d93d58ab6775af57ff822728',
'consensus/src/model/services/reachability.rs':'093888efcbc03916ea24fb3b594c07047a2cc47f45b9ae6380206cef6e5780e7',
'consensus/src/processes/difficulty.rs':'06119bc7d5e818f7be3ab207f4df5f5407e7e879e0e62af2dbcbd6a166a80c0d'}
sha=lambda b:hashlib.sha256(b).hexdigest()
def extract(s,marker):
 a=s.index(marker);b=s.index('{',a);d=1;i=b+1
 # Every extracted item has balanced braces including format strings
 # and comments; verified by pinned file digest and Rust compiler.
 while d:
  if s[i]=='{': d+=1
  elif s[i]=='}':d-=1
  i+=1
 return s[a:i]
def stage(ref,dst):
 src={}
 for rel,pin in PINS.items():
  b=(ref/rel).read_bytes();assert sha(b)==pin,rel;src[rel]=b.decode()
 def find(suffix):return next(v for k,v in src.items()if k.endswith(suffix))
 # Protocol & depth unmodified; merge-set includes original #[cfg(test)]
 # tests disabled since rustc builds ordinary test harness executable.
 o={'protocol.rs':find('ghostdag/protocol.rs'),'mergeset.rs':find('ghostdag/mergeset.rs'),'block_depth.rs':find('processes/block_depth.rs'),'refs.rs':find('utils/src/refs.rs')}
 order=find('ghostdag/ordering.rs')
 assert order.count('use serde::{Deserialize, Serialize};')==1
 assert order.count('#[derive(Eq, Clone, Serialize, Deserialize)]')==1
 o['ordering.rs']=order.replace('use serde::{Deserialize, Serialize};\n','').replace('#[derive(Eq, Clone, Serialize, Deserialize)]','#[derive(Eq, Clone)]')
 store=find('stores/ghostdag.rs')
 methods=extract(store,'impl GhostdagData {')
 o['ghostdag_data.rs']='#[derive(Clone, Default)]\n'+extract(store,'pub struct GhostdagData {')+'\n#[derive(Clone, Copy)]\n'+extract(store,'pub struct CompactGhostdagData {')+'\nimpl GhostdagData {\n'+'\n'.join(extract(methods,m)for m in ('pub fn new(','pub fn new_with_selected_parent(','pub fn mergeset_size(','pub fn add_blue(','pub fn add_red(','pub fn finalize_score_and_work('))+'\n}\n'+extract(store,'pub trait GhostdagStoreReader {')+'\n'
 reach=find('services/reachability.rs')
 o['reachability_trait.rs']=extract(reach,'pub trait ReachabilityService {')+'\n'
 p=find('virtual_processor/processor.rs')
 markers=['pub(crate) fn virtual_finality_point(','fn max_virtual_parent_candidates(','pub(super) fn pick_virtual_parents(','fn mergeset_increase(','fn remove_bounded_merge_breaking_parents(']
 # pub(super) is invalid at root impl; stage wrapper module virtual_reference
 o['virtual_methods.rs']='impl VirtualReference {\n'+'\n'.join(extract(p,x)for x in markers)+'\n}\n'+extract(p,'enum MergesetIncreaseResult {')+'\n'
 dst.mkdir(parents=True,exist_ok=True)
 for name,text in o.items():(dst/name).write_text(text)
 (dst/'reference-source-pins.json').write_text(json.dumps({'original':PINS,'staged':{k:sha(v.encode())for k,v in o.items()},'adaptations':['ordering.rs only serde derive/import omitted','GhostdagData selected exact methods and fields with serde derive removed','exact ReachabilityService trait','virtual_processor five exact original method bodies and enum wrapped in local VirtualReference impl; no method body edits','protocol.rs, mergeset.rs, block_depth.rs, refs.rs byte-identical'],},indent=2)+'\n')
 return dst/'reference-source-pins.json'
if __name__=='__main__':
 a=ArgumentParser();a.add_argument('--reference',type=Path,default=H.parent.parent);a.add_argument('--stage',type=Path,required=True);x=a.parse_args()
 print(stage(x.reference,x.stage))
