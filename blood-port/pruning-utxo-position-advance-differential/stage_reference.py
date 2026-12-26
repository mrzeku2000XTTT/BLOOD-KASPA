#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,runpy,argparse
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sha=lambda x:hashlib.sha256(x).hexdigest()
Q=P/'pruning-snapshot-rust-reference-differential';prior=runpy.run_path(str(Q/'stage_reference.py'),run_name='prior_snapshot');extract=prior['extract']
A=P/'virtual-atomic-chain-commit-differential';a=runpy.run_path(str(A/'stage_reference.py'),run_name='prior_atomic')
C=P/'pruning-utxo-chunk-rust-differential';c=runpy.run_path(str(C/'stage_reference.py'),run_name='prior_chunk')
PINS={**prior['PINS'],**a['PINS'],**{k:v for k,v in c['PINS'].items()if k in ['consensus/src/model/stores/pruning_meta.rs']},'consensus/src/pipeline/pruning_processor/processor.rs':'5d9c24024f745eb05200327be9a873f630b12b1d127bbc33114885d3d30203ca'}
def stage(o,write):
 o.mkdir(parents=True,exist_ok=True)
 for k,v in PINS.items():assert sha((R/k).read_bytes())==v,k
 prior['stage'](R,o)
 p=(R/'consensus/src/pipeline/pruning_processor/processor.rs').read_text();ux=(R/'consensus/src/model/stores/utxo_set.rs').read_text();meta=(R/'consensus/src/model/stores/pruning_meta.rs').read_text();ac=(R/'database/src/access.rs').read_text();it=(R/'database/src/item.rs').read_text();wr=(R/'database/src/writer.rs').read_text()
 out={}
 out['advance.rs']='impl PruningProcessor{\n'+'\n'.join(extract(p,k)for k in ['fn advance_pruning_utxoset(','fn assert_utxo_commitment(','fn confirm_pruning_depth_below_virtual('])+'\n}\n'
 out['utxo_key.rs']='#[derive(Eq,Hash,PartialEq,Debug,Copy,Clone)]\nstruct UtxoKey([u8;UTXO_KEY_SIZE]);\n'+'\n'.join(extract(ux,k)for k in ['impl AsRef<[u8]> for UtxoKey {','impl TryFrom<&[u8]> for UtxoKey {','impl From<TransactionOutpoint> for UtxoKey {','impl From<UtxoKey> for TransactionOutpoint {'])
 out['utxo_store.rs']='impl DbUtxoSetStore{\n'+extract(ux,'pub fn write_diff_batch(')+'\n'+extract(ux,'pub fn iterator(')+'\n}\n'
 out['meta.rs']='impl PruningMetaStores{\n'+'\n'.join(extract(meta,k)for k in ['pub fn utxoset_position(','pub fn set_utxoset_position('])+'\n}\n'
 out['access.rs']='impl<TKey:Clone+AsRef<[u8]>+Eq+std::hash::Hash,TData:Clone+Serialize> CachedDbAccess<TKey,TData>{\n'+'\n'.join(extract(ac,k)for k in ['pub fn write_many(','pub fn delete_many(','fn build_write_key(','fn delete_both_layouts('])+'\n}\n'
 out['item.rs']='impl<T:Clone+Serialize> CachedDbItem<T>{'+extract(it,'pub fn write(&mut self, mut writer:')+'}\n'
 out['writer.rs']=(extract(wr,'pub struct BatchDbWriter')+'\n'+extract(wr,"impl<'a> BatchDbWriter")+'\n'+extract(wr,'impl DbWriter for BatchDbWriter')+'\n'+extract(wr,'impl<T: DbWriter> DbWriter for &mut T')).replace('rocksdb::Error','DbError')
 for k,v in out.items():(o/k).write_text(v)
 old=(o/'reference.rs').read_text().replace('fn main(){','fn previous_snapshot_main(){',1).replace('#[derive(Clone,Debug)]struct TransactionOutpoint','#[derive(Clone,Copy,Debug,Eq,PartialEq,Ord,PartialOrd,Hash)]struct TransactionOutpoint').replace('#[derive(Clone,Debug)]struct ScriptPublicKey','#[derive(Clone,Debug,Eq,PartialEq)]struct ScriptPublicKey').replace('#[derive(Clone,Debug)]struct UtxoEntry','#[derive(Clone,Debug,Eq,PartialEq)]struct UtxoEntry').replace('fn as_slice(&self)->&[u8]{&self.0}}','fn as_slice(&self)->&[u8]{&self.0}fn from_slice(x:&[u8])->Self{Self(x.try_into().unwrap())}}')
 (o/'reference.rs').write_text(old+'\nconst HASH_SIZE:usize=32;\n'+(H/'reference_tail.rs').read_text())
 m=json.dumps(dict(original=PINS,staged={x.name:sha(x.read_bytes())for x in sorted(o.glob('*.rs'))}),sort_keys=True,indent=2)+'\n'
 if write:(H/'RUST-SOURCE-PINS.json').write_text(m)
 else:assert (H/'RUST-SOURCE-PINS.json').read_text()==m
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--write',action='store_true');x=a.parse_args();stage(x.stage,x.write)
