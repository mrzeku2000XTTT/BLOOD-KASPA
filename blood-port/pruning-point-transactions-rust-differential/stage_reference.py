#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,json,runpy
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
prior=runpy.run_path(str(P/'pruning-snapshot-rust-reference-differential/stage_reference.py'),run_name='verified_extract');extract=prior['extract']
PINS={
 'consensus/src/pipeline/virtual_processor/processor.rs':'dbee4f3fcb30c0ed9f4bc27db3c208f6233bf4493e8e7e51a4de7d069e22c5bb',
 'consensus/src/pipeline/virtual_processor/utxo_validation.rs':'dc018541a13ddf7f06eaae96d6f427eff57d3ab63302cfab3fc5bbbcd8bcd2a0',
 'consensus/src/processes/transaction_validator/tx_validation_in_utxo_context.rs':'8e6f22b0f0280df9c3baad39654e3ce15c0b25cc5a97b720add1bbdc721e6786',
 'consensus/core/src/constants.rs':'e972b0582b2e40566cb0fc1140da7cd7de88d681104a0b6b63d7a5b2e06d3a2e',
 'consensus/core/src/tx.rs':'23a2a831a1670505927bf660ac12d8bd76d240903bce5605fb0dc8454237c695',
 'consensus/core/src/mass/mod.rs':'044a6922ac8b3638ef720e90228323c578cad3a7236537513da8a9a423452718',
 'consensus/core/src/hashing/mod.rs':'06753f6981ab9b0d2a26598ca43e6599886a70fed75f767cb559b66b7bbcf213',
 'consensus/core/src/hashing/sighash.rs':'b510118f3eedd2c9cd18ae872e6c1db9c26e9bd614eefc6bbd183f8ede5275ba',
 'consensus/core/src/hashing/sighash_type.rs':'5ecfca02a95bac103f108fb5633453b98695f269f2bc491383abb0e21aa76916',
 'crypto/txscript/src/covenants.rs':'152ff055a603aa50cc24fdf8a8ae281b944892e1c0a55631425652cd54c08ec0',
 'crypto/hashes/src/hashers.rs':'752f6e6353b1316732e3141c8ac8a92094be70314e47ea83bb6dd68d5ca951c5'}
def stage(o,write):
 o.mkdir(parents=True,exist_ok=True);src=[]
 for k,d in PINS.items():
  x=(R/k).read_bytes();assert sha(x)==d,k;src.append(x.decode())
 proc,uv,v,constants,tx,mass,he,sig,stype,cov,hashers=src
 # Exact original post-copy continuation, including predicate, partial
 # multiset/status batch, and virtual-calculation call. The latter is a
 # semantic event adapter, never performs a real accepted-state mutation.
 f=extract(proc,'pub fn import_pruning_point_utxo_set(')
 tail=f[f.index('        let virtual_read = self.virtual_stores.upgradable_read();'):]
 out={'tail.rs':'impl VirtualStateProcessor{fn post_copy(&self,new_pruning_point:Hash,imported_utxo_multiset:MuHash)->PruningImportResult<()> {let new_pruning_point_header=self.headers_store.get_header(new_pruning_point).unwrap();\n'+tail+'\n}\n'}
 out['virtual_tx.rs']='impl VirtualStateProcessor{\n'+extract(uv,'pub(crate) fn validate_transactions_in_parallel')+'\n'+extract(uv,'pub(super) fn validate_transaction_in_utxo_context').replace('pub(super) fn','pub(crate) fn',1)+'\n}'
 out['validator.rs']='impl TransactionValidator{\n'+'\n'.join(extract(v,k)for k in ['pub fn validate_populated_transaction_and_get_fee','fn check_feerate_threshold','fn check_transaction_coinbase_maturity','fn check_transaction_input_amounts','fn check_transaction_output_values','fn check_mass_commitment','fn check_sequence_lock','fn check_covenant_info'])+'\n}\n'
 out['flags.rs']='#[derive(Clone,Copy,Debug,Eq,PartialEq)]\n'+extract(v,'pub enum TxValidationFlags')+'\n'
 out['mass.rs']='impl MassCalculator{\n'+extract(mass,'pub fn calc_contextual_masses')+'\n}\n'+extract(mass,'pub fn calc_storage_mass')+'\n'+extract(mass,'pub fn utxo_plurality')+'\n'+extract(mass,'pub trait UtxoPlurality')+'\n'+extract(mass,'impl UtxoPlurality for UtxoEntry')+'\n'+extract(mass,'impl UtxoPlurality for TransactionOutput')+'\n#[derive(Clone,Copy)]\n'+extract(mass,'pub struct UtxoCell')+'\n'+extract(mass,'impl UtxoCell')+'\n'+extract(mass,'impl From<&UtxoEntry> for UtxoCell')+'\n'+extract(mass,'impl From<&TransactionOutput> for UtxoCell')+'\n'
 out['constants.rs']='\n'.join(l for l in constants.splitlines() if any(l.startswith('pub const '+q+':')for q in ['MAX_SOMPI','SOMPI_PER_KASPA','SEQUENCE_LOCK_TIME_DISABLED','SEQUENCE_LOCK_TIME_MASK']))+'\n'
 out['hashers.rs']=extract(hashers,'pub trait HasherBase')+'\n'+extract(hashers,'pub trait Hasher:')+'\n#[macro_export]\n'+extract(hashers,'macro_rules! blake2b_hasher')+'\n#[macro_export]\n'+extract(hashers,'macro_rules! impl_hasher')+'\nblake2b_hasher! {struct TransactionSigningHash => b"TransactionSigningHash"}\n'
 out['extensions.rs']=extract(he,'pub trait HasherExtensions')+'\n'+extract(he,'impl<T: HasherBase> HasherExtensions for T')+'\n'
 out['sighash.rs']='#[derive(Default)]\n'+extract(sig,'pub struct SigHashReusedValuesUnsync')+'\n'+extract(sig,'impl SigHashReusedValuesUnsync')+'\n'+extract(sig,'pub trait SigHashReusedValues')+'\n'+extract(sig,'impl SigHashReusedValues for SigHashReusedValuesUnsync')+'\n'+'\n'.join(extract(sig,k)for k in ['pub fn previous_outputs_hash','pub fn sequences_hash','pub fn sig_op_counts_hash','pub fn payload_hash','pub fn outputs_hash','pub fn hash_outpoint','pub fn hash_output','pub fn hash_script_public_key','pub fn calc_schnorr_signature_hash'])+'\n'
 out['sighash_type.rs']=stype[stype.index('pub const SIG_HASH_ALL'):stype.index('impl fmt::Display')].replace(', Serialize, Deserialize','').replace('#[cfg_attr(feature = "wasm32-sdk", wasm_bindgen)]\n','')
 out['covenants.rs']='\n'.join([extract(cov,'pub struct CovenantInputContext'),extract(cov,'impl CovenantInputContext'), '#[derive(Default)]'+extract(cov,'pub struct CovenantSharedContext'),'#[derive(Default)]'+extract(cov,'pub struct CovenantsContext'),'impl CovenantsContext{'+extract(cov,'pub fn from_tx')+'}\n'])
 for k,v in out.items():(o/k).write_text(v)
 (o/'reference.rs').write_bytes((H/'reference.rs').read_bytes())
 (o/'schnorr.rs').write_bytes((H/'schnorr.rs').read_bytes())
 m=json.dumps(dict(original=PINS,staged={x.name:sha(x.read_bytes())for x in sorted(o.glob('*.rs'))}),indent=2,sort_keys=True)+'\n'
 if write:(H/'RUST-SOURCE-PINS.json').write_text(m)
 else:assert (H/'RUST-SOURCE-PINS.json').read_text()==m
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);a.add_argument('--write',action='store_true');x=a.parse_args();stage(x.stage,x.write)
