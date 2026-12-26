#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,runpy,argparse
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
prior=runpy.run_path(str(P/'pruning-snapshot-rust-reference-differential/stage_reference.py'),run_name='prior_extract');extract=prior['extract']
PINS={
'consensus/src/pipeline/virtual_processor/processor.rs':'dbee4f3fcb30c0ed9f4bc27db3c208f6233bf4493e8e7e51a4de7d069e22c5bb',
'consensus/src/model/stores/selected_chain.rs':'cc6d6ec4e8d4790c62bd7e844b5cadf044b6a7c32bb679930f6518b99815070f',
'consensus/src/model/stores/mod.rs':'eb09898a2c48b9d0dd3caff18a3df98ea94f7453915108beb4ecf04b6d004fd4',
'consensus/src/model/stores/virtual_state.rs':'1151b8ccb2ea17e77d32dab746c7b00f13680300738d4863435bcceddc265d47',
'consensus/src/model/stores/utxo_set.rs':'28c859a95045f1d87654ee8daa819295a045f3e080524899575256b6eac0b80f',
'consensus/src/processes/traversal_manager.rs':'f7aa688f5e1dfe13200656849754dfbf05dd4c5fe5502b9f78acf84fe61f21ae',
'database/src/access.rs':'575a7692985cf92dbf7c710c6dc0a9da15e91a1a59022b2d94159f58a6aa4bc5',
'database/src/item.rs':'e3358d4afa0fd188582426d990cc758e0df5094fff0456b9b54c4dabe464ea68',
'database/src/writer.rs':'a49b2078bc0c3f02202d19dd3316d93d585db188534ca21b4252bab00a0ad57f',
'database/src/registry.rs':'d5b950840bae5aa1a23ab2abb0822a9b6f8ed98249882b342eb6cc7ef11db0f8'}
def stage(o,write):
 o.mkdir(parents=True,exist_ok=True);src=[]
 for k,v in PINS.items():
  b=(R/k).read_bytes();assert sha(b)==v,k;src.append(b.decode())
 proc,ch,md,vs,ux,tr,ac,it,wr,reg=src
 for z in ['ChainHashByIndex = 20','ChainIndexByHash = 21','ChainHighestIndex = 22','VirtualUtxoset = 27','VirtualState = 28']:assert z in reg
 assert 'POST_TOCCATA_VIRTUAL_STATE_VERSION: u8 = 1;' in vs
 out={}
 out['commit.rs']='impl Processor{'+extract(proc,'fn commit_virtual_state(')+'}\n'
 out['chain.rs']='impl DbSelectedChainStore{\n'+extract(ch[ch.index('impl SelectedChainStoreReader for DbSelectedChainStore'):],'fn get_by_hash(')+'\n'+extract(ch[ch.index('impl SelectedChainStoreReader for DbSelectedChainStore'):],'fn get_by_index(')+'\n'+extract(ch[ch.index('impl SelectedChainStoreReader for DbSelectedChainStore'):],'fn get_tip(')+'\n'+extract(ch[ch.index('impl SelectedChainStore for DbSelectedChainStore'):],'fn apply_changes(')+'\n}\n'
 out['key.rs']='#[derive(Clone,Copy,Eq,PartialEq,Hash,Debug)]\n'+next(x for x in md.splitlines()if x.startswith('pub(crate) struct U64Key'))+'\n'+extract(md,'impl From<u64> for U64Key')+'\n'+extract(md,'impl AsRef<[u8]> for U64Key')+'\n'
 out['utxo_key.rs']='#[derive(Eq,PartialEq,Hash,Clone,Copy,Debug)]\nstruct UtxoKey([u8;UTXO_KEY_SIZE]);\n'+extract(ux,'impl AsRef<[u8]> for UtxoKey')+'\n'+extract(ux,'impl From<TransactionOutpoint> for UtxoKey')
 out['utxo_store.rs']='impl DbUtxoSetStore{'+extract(ux,'pub fn write_diff_batch(')+'}\n'
 out['virtual_store.rs']='impl DbVirtualStateStore{'+extract(vs,'pub fn set_batch(')+'}\n'
 out['traversal.rs']='impl Traversal{'+extract(tr,'pub fn calculate_chain_path(')+'}\n'
 out['access.rs']='impl<TKey:Clone+AsRef<[u8]>+Eq+std::hash::Hash,TData:Clone+Serialize> CachedDbAccess<TKey,TData>{\n'+'\n'.join(extract(ac,k)for k in ['pub fn write(','pub fn write_many(','pub fn delete(','pub fn delete_many(','fn build_write_key(','fn delete_both_layouts('])+'\n}\n'
 out['item.rs']='impl<T:Clone+Serialize> CachedDbItem<T>{'+extract(it,'pub fn write(&mut self, mut writer:')+'}\n'
 out['writer.rs']=(extract(wr,'pub struct BatchDbWriter')+'\n'+extract(wr,"impl<'a> BatchDbWriter")+'\n'+extract(wr,'impl DbWriter for BatchDbWriter')+'\n'+extract(wr,'impl<T: DbWriter> DbWriter for &mut T')).replace('rocksdb::Error','DbError')
 for k,v in out.items():(o/k).write_text(v)
 (o/'reference.rs').write_bytes((H/'reference.rs').read_bytes())
 m=json.dumps(dict(original=PINS,staged={x.name:sha(x.read_bytes())for x in sorted(o.glob('*.rs'))}),indent=2,sort_keys=True)+'\n'
 if write:(H/'RUST-SOURCE-PINS.json').write_text(m)
 else:assert (H/'RUST-SOURCE-PINS.json').read_text()==m
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);a.add_argument('--write',action='store_true');x=a.parse_args();stage(x.stage,x.write)
