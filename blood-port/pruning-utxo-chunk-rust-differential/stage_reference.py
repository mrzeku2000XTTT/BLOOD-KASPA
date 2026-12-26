#!/usr/bin/env python3
from pathlib import Path
import hashlib,runpy,json,argparse
H=Path(__file__).resolve().parent;P=H.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
Q=P/'pruning-snapshot-rust-reference-differential'
assert sha((Q/'SOURCE-SHA256.txt').read_bytes())=='15a5bf281db18253ea1c7292de6ffc88b3f6d40371df4903ded3a0ee0a0251fb'
for l in (Q/'SOURCE-SHA256.txt').read_text().splitlines():v,k=l.split(maxsplit=1);assert sha((Q/k).read_bytes())==v,k
prior=runpy.run_path(str(Q/'stage_reference.py'),run_name='prior_smt_reference');extract=prior['extract']
PINS={
'consensus/src/model/stores/utxo_set.rs':'28c859a95045f1d87654ee8daa819295a045f3e080524899575256b6eac0b80f',
'consensus/src/model/stores/pruning_meta.rs':'709eb02ce1befdb1da7cb1ed86b9634a039373ebbce8a908f45b8c13ea467c06',
'database/src/access.rs':'575a7692985cf92dbf7c710c6dc0a9da15e91a1a59022b2d94159f58a6aa4bc5',
'database/src/writer.rs':'a49b2078bc0c3f02202d19dd3316d93d585db188534ca21b4252bab00a0ad57f',
'database/src/registry.rs':'d5b950840bae5aa1a23ab2abb0822a9b6f8ed98249882b342eb6cc7ef11db0f8',
'database/src/item.rs':'e3358d4afa0fd188582426d990cc758e0df5094fff0456b9b54c4dabe464ea68',
'protocol/p2p/src/convert/messages.rs':'30415f7c2d6fec2a4b50e0edeb9169cd20df80507ed8bae4deaf43467439dec5',
'protocol/p2p/src/convert/tx.rs':'5be9aad0fae8df0702cc72425834ee189c5fadb15a3e460d033bb4e459f4423a',
'protocol/p2p/src/convert/hash.rs':'8a2d816f2099525d4a01db76d55ab2dd760cf28675666f997413d4303c22281f',
'protocol/flows/src/v10/request_pruning_point_utxo_set.rs':'b43282050f4672d614f1d5f6d766b462dfdf1b5555d2c657819c4f86e9c88f07',
'consensus/src/consensus/mod.rs':'4ac6d5b83a335dec49071886130e4abc01b4558fd64ac71449a0262b0403814d',
'consensus/src/pipeline/virtual_processor/processor.rs':'dbee4f3fcb30c0ed9f4bc27db3c208f6233bf4493e8e7e51a4de7d069e22c5bb',
'protocol/flows/src/ibd/flow.rs':'c04e5ea78cb883f2b0b17ed9edf21a412efca6d161dfade41b7023001d0e7fc7',
'protocol/flows/src/ibd/streams.rs':'3fa33035e3c96e3939aaacdf4911fc4f0c981600b0fb0baeb410e7932a74a7a8'}
def stage(r,o):
 prior['stage'](r,o);a={}
 for k,v in PINS.items():b=(r/k).read_bytes();assert sha(b)==v,k;a[k]=b.decode()
 utxo,meta,access,writer,registry,item,messages,tx,hash,send,cons,virt,flow,streams=a.values()
 assert 'PruningUtxoset = 11,'in registry and 'PruningUtxosetPosition = 12,'in registry and 'VirtualUtxoset = 27,'in registry and 'PruningUtxosetSyncFlag = 60,'in registry
 assert 'const CHUNK_SIZE: usize = 1000;'in send and 'pub const IBD_BATCH_SIZE: usize = 99;'in streams
 out={}
 out['utxo_key.rs']='#[derive(Eq,Hash,PartialEq,Debug,Copy,Clone)]\nstruct UtxoKey([u8;UTXO_KEY_SIZE]);\n'+'\n'.join(extract(utxo,k)for k in ['impl AsRef<[u8]> for UtxoKey {','impl TryFrom<&[u8]> for UtxoKey {','impl From<TransactionOutpoint> for UtxoKey {','impl From<UtxoKey> for TransactionOutpoint {'])
 out['db_access.rs']='impl<TKey:Clone+AsRef<[u8]>+Eq+std::hash::Hash,TData:Clone+Serialize> CachedDbAccess<TKey,TData>{\n'+'\n'.join(extract(access,k)for k in ['pub fn write_many(','pub fn write_many_without_cache(','fn build_write_key('])+'\n}\n'
 out['db_writer.rs']=(extract(writer,'impl DbWriter for DirectDbWriter<\'_> {')+'\n'+extract(writer,'impl<T: DbWriter> DbWriter for &mut T {')).replace('rocksdb::Error','DbError')+'\n'
 out['utxo_store.rs']='impl DbUtxoSetStore{\n'+extract(utxo[utxo.index('impl UtxoSetStore for DbUtxoSetStore'):],'fn write_many(')+'\n'+extract(utxo,'pub fn write_from_iterator_without_cache(')+'\n'+extract(utxo,'pub fn iterator(')+'\n'+extract(utxo,'pub fn clear(')+'\n'+extract(utxo[utxo.index('impl UtxoSetStoreReader for DbUtxoSetStore'):],'fn seek_iterator(')+'\n}\n'
 out['meta.rs']='impl PruningMetaStores{\n'+'\n'.join(extract(meta,k)for k in ['pub fn utxoset_position(','pub fn set_utxoset_position(','pub fn set_pruning_utxoset_stable_flag(','pub fn pruning_utxoset_stable_flag('])+'\n}\n'
 out['item.rs']='impl<T:Clone+Serialize> CachedDbItem<T>{\n'+extract(item,'pub fn write(&mut self, mut writer:')+'\n}\n'
 option=(r/'protocol/p2p/src/convert/option.rs').read_bytes();assert sha(option)=='454342af75d63f0d4baa453d334173e7329065aa780724933ce4a5cea5c9efe1'
 out['convert.rs']=option.decode().replace('//!','//').replace('use super::error::ConversionError;','')+'\n'+extract(hash,'impl TryFrom<protowire::Hash> for Hash {')+'\n'+'\n'.join(extract(tx,k)for k in ['impl TryFrom<protowire::TransactionId> for TransactionId {','impl TryFrom<protowire::Outpoint> for TransactionOutpoint {','impl TryFrom<protowire::ScriptPublicKey> for ScriptPublicKey {','impl TryFrom<protowire::UtxoEntry> for UtxoEntry {','impl TryFrom<protowire::OutpointAndUtxoEntryPair> for (TransactionOutpoint, UtxoEntry) {'])+'\n'+extract(messages,'impl TryFrom<protowire::PruningPointUtxoSetChunkMessage> for Vec<(TransactionOutpoint, UtxoEntry)> {')+'\n'
 # Exact original root check, PP position and virtual copy prefix only.
 fun=extract(virt,'pub fn import_pruning_point_utxo_set(');fun=fun[:fun.index('        let virtual_read = self.virtual_stores.upgradable_read();')]+'        Ok(())\n    }'
 out['consensus.rs']='impl UtxoReference{\n'+'\n'.join(extract(cons,k)for k in ['fn append_imported_pruning_point_utxos(','fn clear_pruning_utxo_set(','fn set_pruning_utxoset_stable_flag(','fn is_pruning_utxoset_stable(','fn get_pruning_point_utxos('])+ '\n'+fun+'\n}\n'
 out['consensus.rs']=out['consensus.rs'].replace('rocksdb::WriteBatch','WriteBatch')
 # Exact async receive stream body with synchronous deterministic
 # ready-future router/timeout adapter; no real network or clock.
 frag=streams[streams.index("pub struct PruningPointUtxosetChunkStream<"):]
 out['chunk_stream.rs']=extract(frag,'pub struct PruningPointUtxosetChunkStream<')+'\n'+extract(frag,"impl<'a, 'b> PruningPointUtxosetChunkStream<'a, 'b> {")+'\n'
 for k,v in out.items():(o/k).write_text(v)
 # Prior verified original MuHash/hash adapters compiled in same module.
 # Only prior test main renamed; add Copy to modeled original outpoint,
 # matching real upstream type.
 z=(o/'reference.rs').read_text();z=z.replace('fn main(){','fn prior_snapshot_main(){',1).replace('#[derive(Clone,Debug)]struct TransactionOutpoint','#[derive(Clone,Copy,Debug)]struct TransactionOutpoint')
 z=z.replace('fn as_slice(&self)->&[u8]{&self.0}}','fn as_slice(&self)->&[u8]{&self.0}fn from_slice(x:&[u8])->Self{Self(x.try_into().unwrap())}}')
 (o/'reference.rs').write_text(z+'\n'+(H/'batch_reference.rs').read_text())
 (o/'UTXO-RUST-SOURCE-PINS.json').write_text(json.dumps(dict(original=dict(PINS,**{'protocol/p2p/src/convert/option.rs':sha(option)}),prior_snapshot_ledger=sha((Q/'SOURCE-SHA256.txt').read_bytes()),staged={p.name:sha(p.read_bytes())for p in sorted(o.glob('*.rs'))}),indent=2,sort_keys=True)+'\n')
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);x=a.parse_args();stage(P.parent,x.stage)
