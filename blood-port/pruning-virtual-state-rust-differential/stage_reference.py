#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,runpy,argparse,tempfile,shutil
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
Q=P/'pruning-point-transactions-rust-differential'
assert sha((Q/'SOURCE-SHA256.txt').read_bytes())=='dda2963633a41c8b095fc75b4367aee59fddf5726a0a230a85391ac7b0b0715b'
for l in (Q/'SOURCE-SHA256.txt').read_text().splitlines():
 d,k=l.split(maxsplit=1);assert sha((Q/k).read_bytes())==d,k
prior=runpy.run_path(str(Q/'stage_reference.py'));extract=prior['extract']
PINS={
'consensus/src/pipeline/virtual_processor/processor.rs':'dbee4f3fcb30c0ed9f4bc27db3c208f6233bf4493e8e7e51a4de7d069e22c5bb',
'consensus/src/pipeline/virtual_processor/utxo_validation.rs':'dc018541a13ddf7f06eaae96d6f427eff57d3ab63302cfab3fc5bbbcd8bcd2a0',
'consensus/core/src/utxo/utxo_diff.rs':'f4b41e69c9a5d9e6f4230ccbb1a08af2516914e3887dbc298f2cf82110ced3d6',
'consensus/core/src/utxo/utxo_collection.rs':'8bf2e12bf10bb890a9b6ababdd49cb44eb74e1789a6e2c4aaede97f30c28ade7',
'consensus/core/src/muhash.rs':'ef858f066b7c427822d6b52a534ebd5745024b7d091de830511e468b05ccc376',
'crypto/muhash/src/lib.rs':'0a7997c771bc56afadbef8d65d344f471f936852f3ed4cee0bf0626ac90f9aef',
'consensus/src/model/stores/virtual_state.rs':'1151b8ccb2ea17e77d32dab746c7b00f13680300738d4863435bcceddc265d47'}
def stage(o,write):
 o.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='prior-source-') as td:
  p=Path(td);prior['stage'](p,False)
  for z in p.glob('*.rs'):shutil.copyfile(z,o/z.name)
 src=[]
 for k,d in PINS.items():
  b=(R/k).read_bytes();assert sha(b)==d,k;src.append(b.decode())
 pr,uv,df,co,mh,lib,vs=src
 out={}
 out['virtual_methods.rs']='impl CalcProcessor{\n'+'\n'.join(extract(pr,k).replace('pub(super) fn','pub(crate) fn',1)for k in ['fn calculate_and_commit_virtual_state','pub(super) fn calculate_virtual_state','fn commit_virtual_state'])+'\n}'+extract(vs,'pub struct VirtualState')+'\nimpl VirtualState{'+extract(vs,'pub fn new(')+'\n}\n'
 out['selected_utxo.rs']='pub struct UtxoProcessingContext'+extract(uv,"pub(super) struct UtxoProcessingContext").split('struct UtxoProcessingContext',1)[1]+'\n'+extract(uv,"impl<'a> UtxoProcessingContext<'a>")+'\nimpl CalcProcessor{\n'+extract(uv,'pub(super) fn calculate_utxo_state').replace('pub(super) fn','pub(crate) fn',1)+'\n'+extract(uv,'pub(crate) fn validate_transactions_with_muhash_in_parallel').replace('SmallVec<[(ValidatedTransaction<\'a>, u32); 2]>','Vec<(ValidatedTransaction<\'a>, u32)>').replace('smallvec!','vec!').replace('.reduce(\n                    || (vec![], MuHash::new()),','.fold(\n                    (vec![], MuHash::new()),')+'\n}\n'
 out['diff.rs']='#\u005bderive(Clone,Default,Debug)\u005d\n'+extract(df,'pub struct UtxoDiff')+'\n'+extract(df,'pub trait ImmutableUtxoDiff')+'\n'+extract(df,'impl ImmutableUtxoDiff for UtxoDiff')+'\nimpl UtxoDiff{\n'+'\n'.join(extract(df,k)for k in ['pub fn with_diff_in_place','pub fn add_transaction','fn remove_entry','fn add_entry'])+'\n}\n'+extract(co,'pub trait UtxoCollectionExtensions')+'\n'+extract(co,'impl UtxoCollectionExtensions for UtxoCollection')+'\n'+extract(co,'pub(super) fn intersection_with_remainder_having_daa_score_in_place').replace('pub(super) fn','fn',1)
 tail=extract(pr,'pub fn import_pruning_point_utxo_set(')
 out['post_copy.rs']='impl CalcProcessor{fn post_copy(&self,new_pruning_point:Hash,imported_utxo_multiset:MuHash)->PruningImportResult<()> {let new_pruning_point_header=self.headers_store.get_header(new_pruning_point).unwrap();\n'+tail[tail.index('        let virtual_read = self.virtual_stores.upgradable_read();'):]+'\n}\n'
 out['muhash.rs']='#[derive(Clone,Debug)]\n'+extract(lib,'pub struct MuHash {')+'\n'+extract(lib,'impl MuHash {')+'\n'+extract(lib,'pub struct MuHashElementBuilder')+'\n'+extract(lib,"impl HasherBase for MuHashElementBuilder")+'\n'+extract(lib,"impl<'a> MuHashElementBuilder<'a>")+'\n'+extract(lib,'fn data_to_element')+'\n'+extract(mh,'pub trait MuHashExtensions')+'\n'+extract(mh,'impl MuHashExtensions for MuHash')+'\n'+extract(mh,'fn write_utxo')
 for k,v in out.items():(o/k).write_text(v)
 # Prior exact transaction validator and public signature adapter. Add
 # independently preimage-verified tx IDs into typed fixture, plus exact
 # entry/tx-id accessors used by original UTXO/MuHash methods.
 old=(o/'reference.rs').read_text()
 old=old.replace('private_interfaces,','private_interfaces,unused_macros,').replace('#![allow(', '#![feature(let_chains)]\n#![allow(',1)
 old=old.replace('struct Transaction{version:', 'struct Transaction{id:Hash,version:').replace('fn id(&self)->Hash{ZERO_HASH /* log only, independent full ID/body in fixture */}','fn id(&self)->Hash{self.id}')
 old=old.replace('Transaction{version,inputs,outputs','Transaction{id:ZERO_HASH,version,inputs,outputs')
 old=old.replace('struct ValidatedTransaction<\'a>{populated:PopulatedTransaction<\'a>,fee:u64}',"struct ValidatedTransaction<'a>{populated:PopulatedTransaction<'a>,fee:u64,calculated_fee:u64}").replace('Self{populated,fee}}','Self{populated,fee,calculated_fee:fee}}')
 old=old.replace('fn main(){','fn prior_main(){',1)
 # Prior root validation's ID accessor now has a real source identity.
 old=old.replace('fn tx(&self)->&Transaction;fn entries(&self)->&[UtxoEntry];','fn tx(&self)->&Transaction;fn entries(&self)->&[UtxoEntry];fn id(&self)->Hash{self.tx().id()}')
 old+='\n'+(H/'virtual_reference.rs').read_text()
 (o/'reference.rs').write_text(old)
 (o/'field.rs').write_bytes((H/'field.rs').read_bytes())
 m=json.dumps(dict(original=PINS,prior_point_ledger=sha((Q/'SOURCE-SHA256.txt').read_bytes()),staged={x.name:sha(x.read_bytes())for x in sorted(o.glob('*.rs'))}),indent=2,sort_keys=True)+'\n'
 if write:(H/'RUST-SOURCE-PINS.json').write_text(m)
 else:assert (H/'RUST-SOURCE-PINS.json').read_text()==m
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);a.add_argument('--write',action='store_true');x=a.parse_args();stage(x.stage,x.write)
