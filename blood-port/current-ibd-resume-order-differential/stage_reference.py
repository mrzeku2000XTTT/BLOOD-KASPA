#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,runpy,argparse
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
extract=runpy.run_path(str(P/'pruning-snapshot-rust-reference-differential/stage_reference.py'))['extract']
FILES=['protocol/flows/src/ibd/flow.rs','protocol/flows/src/ibd/negotiate.rs','consensus/core/src/blockstatus.rs','consensus/src/model/stores/pruning_meta.rs','consensus/core/src/config/params.rs','consensus/core/src/config/bps.rs','consensus/core/src/config/genesis.rs']
def stage(o,write):
 o.mkdir(parents=True,exist_ok=True);p={k:sha((R/k).read_bytes())for k in FILES};src=[(R/k).read_text()for k in FILES];flow,neg,status,meta,*_=src
 out={'status.rs':'#[derive(Clone,Copy,Debug,Eq,PartialEq)]\n'+extract(status,'pub enum BlockStatus {')+'\nimpl BlockStatus{'+extract(status,'pub fn has_block_body(')+'}\n',
 'ibd_type.rs':extract(flow,'pub enum IbdType {'),'negotiation.rs':extract(neg,'pub struct ChainNegotiationOutput {'),
 'meta.rs':'impl PruningMetaStores{\n'+'\n'.join(extract(meta,k)for k in ['pub fn pruning_utxoset_stable_flag(','pub fn get_body_missing_anticone(','pub fn is_anticone_fully_synced(','pub fn pruning_smt_stable_flag(','pub fn is_in_transitional_ibd_state('])+'\n}\n'}
 sync=extract(flow,'async fn sync_headers(');tail=sync[sync.index('        if consensus.async_get_block_status(syncer_virtual_selected_parent)'):]
 out['workflow.rs']='impl IbdFlow{\n'+'\n'.join(extract(flow,k)for k in ['async fn ibd(&mut self,','async fn determine_ibd_type(','async fn ibd_with_headers_proof(','async fn pruning_point_catchup(','async fn sync_new_utxo_set(','async fn sync_missing_trusted_bodies('])+'\nasync fn header_status_tail(&mut self,consensus:&ConsensusProxy,syncer_virtual_selected_parent:Hash,relay_block:&Block)->Result<(),ProtocolError>{\n'+tail+'\n}\n'
 for n,v in out.items():(o/n).write_text(v)
 (o/'reference.rs').write_bytes((H/'reference.rs').read_bytes());m=json.dumps(dict(original=p,staged={x.name:sha(x.read_bytes())for x in sorted(o.glob('*.rs'))}),sort_keys=True,indent=2)+'\n'
 if write:(H/'RUST-SOURCE-PINS.json').write_text(m)
 else:assert m==(H/'RUST-SOURCE-PINS.json').read_text()
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--write',action='store_true');x=a.parse_args();stage(x.stage,x.write)
