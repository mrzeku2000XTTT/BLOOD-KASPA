#!/usr/bin/env python3
"""Source and arithmetic oracle only, no compiled or runtime comparison."""
import argparse,hashlib,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser()
for n in ('rust','blood-repo','bincode','prior-catchup-receipt','header-contract','storage-contract','verified-catchup-owner'):p.add_argument('--'+n,type=Path,required=True)
p.add_argument('--out',type=Path,required=True);a=p.parse_args()
sha=lambda b:hashlib.sha256(b).hexdigest()
U=a.rust;B=a.blood_repo/'blood-port';C=a.bincode
pin='2607c4629fe3eddad4e957247c6955358fc96e04'
baseline='1b6aa52e955300c94b2d2a99b8c26d4a80eaa91b'
assert subprocess.check_output(['git','-C',str(U),'rev-parse','HEAD'],text=True).strip()==pin
upstream_paths=[
 'database/src/registry.rs','database/src/item.rs','database/src/access.rs','database/src/key.rs','database/src/set_access.rs',
 'crypto/hashes/src/lib.rs','utils/src/serde_bytes_fixed_ref/ser.rs','utils/src/serde_bytes_fixed_ref/de.rs','consensus/src/model/stores/pruning_meta.rs',
 'consensus/src/model/stores/pruning.rs','consensus/src/model/stores/past_pruning_points.rs','consensus/src/model/stores/virtual_state.rs','consensus/src/model/stores/selected_chain.rs',
 'consensus/src/model/stores/block_transactions.rs','consensus/src/model/stores/statuses.rs','consensus/src/model/stores/tips.rs','consensus/core/src/blockstatus.rs',
 'consensus/src/consensus/storage.rs','consensus/src/consensus/mod.rs','consensus/src/processes/traversal_manager.rs',
 'consensus/src/pipeline/deps_manager.rs','consensus/src/pipeline/body_processor/processor.rs','consensus/src/pipeline/body_processor/body_validation_in_context.rs','consensus/src/pipeline/body_processor/body_validation_in_isolation.rs',
 'protocol/flows/src/ibd/flow.rs','protocol/flows/src/ibd/streams.rs','protocol/flows/src/v10/request_block_bodies.rs','protocol/p2p/src/common.rs','protocol/p2p/src/core/router.rs','Cargo.lock'
]
files={}
for n in upstream_paths:
 b=(U/n).read_bytes();assert b==subprocess.check_output(['git','-C',str(U),'show',pin+':'+n]),n;files[n]=sha(b)
blood_paths=[
 'utxo-persistence/codec.blood','storage-journal/disk.blood','archive-pruning-bundle-durable/codec.blood','archive-pruning-bundle-durable/authority.blood','archive-pruning-bundle-durable/disk.blood',
 'archive-pruning-position-recovery/disk.blood','archive-cold-body-state-admission/body_pipeline.blood','current-ibd-resume-order-differential/resume.blood','archive-complete-ibd-loopback/common/complete.blood',
 'archive-complete-ibd-loopback/client/client.blood'
]
blood_pins={}
for n in blood_paths:
 b=(B/n).read_bytes();assert b==subprocess.check_output(['git','-C',str(a.blood_repo),'show',baseline+':blood-port/'+n]),n;blood_pins[n]=sha(b)
checks={}
def within(text,begin,end):
 assert text.count(begin)==1 and text.count(end)==1,(begin,end);return text[text.index(begin):text.index(end)]
def ordered(name,text,tags):
 i=0
 for tag in tags:
  j=text.find(tag,i);assert j>=0,(name,tag);i=j+len(tag)
 checks[name]=len(tags)
s=lambda n:(U/n).read_text()
registry=s('database/src/registry.rs')
ordered('original_registry',registry,['BlockTransactions = 2','PruningUtxosetPosition = 12','PruningPoint = 13','Statuses = 23','Tips = 24','PruningUtxosetSyncFlag = 60','BodyMissingAnticone = 61','SmtSyncFlag = 75','[value as u8].to_vec()'])
meta=s('consensus/src/model/stores/pruning_meta.rs')
ordered('original_singleton',meta,['body_missing_anticone_blocks: CachedDbItem<Vec<Hash>>','body_missing_anticone_blocks: CachedDbItem::new','set_body_missing_anticone','body_missing_anticone_blocks.write(BatchDbWriter::new(batch), &body_missing_anticone)','get_body_missing_anticone','body_missing_anticone_blocks.read().optional().unwrap().unwrap_or(vec![])'])
item=s('database/src/item.rs')
ordered('unversioned_key',item,['pub fn new(db: Arc<DB>, key: Vec<u8>)','live_key: key, legacy_key: None','pub fn write','bincode::serialize(item)?','writer.put(&self.live_key, bin_data)?'])
ser=s('utils/src/serde_bytes_fixed_ref/ser.rs')
ordered('fixed_hash_nonhuman',ser[ser.index('macro_rules! serde_impl_ser_fixed_bytes_ref'):],['serializer.is_human_readable()','serializer.serialize_tuple(len)?','serde::ser::SerializeTuple::serialize_element(&mut t, v)?','serde::ser::SerializeTuple::end(t)'])
assert 'serde_impl_ser_fixed_bytes_ref!(Hash, HASH_SIZE)' in s('crypto/hashes/src/lib.rs')
bd=(C/'src/lib.rs').read_text();config=(C/'src/config/mod.rs').read_text()
ordered('bincode_default',bd[bd.index('pub fn serialize<T: ?Sized>'):],['DefaultOptions::new()','.with_fixint_encoding()','.allow_trailing_bytes()','.serialize(value)'])
assert 'type Endian = LittleEndian;' in config
# This is stricter local physical decoding, not a claim of original acceptance
# of malformed values: bincode convenience functions allow trailing bytes.
assert 'fn serialize_seq' in (C/'src/ser/mod.rs').read_text()
intr=within(s('consensus/src/consensus/mod.rs'),'    pub fn intrusive_pruning_point_store_writes(', '    fn get_and_verify_path_to_new_pruning_point(')
ordered('intrusive_single_batch',intr,['let mut batch = WriteBatch::default()','pruning_point_write.set_batch','past_pruning_points_store.insert_batch','set_retention_period_root','state.set_batch','delete_all_tips','init_batch','init_with_pruning_point','set_pruning_utxoset_stable_flag(&mut batch, false)','set_pruning_smt_stable_flag(&mut batch, false)','anticone(new_pruning_point, [syncer_sink].into_iter(), None)?','anticone.push(new_pruning_point)','set_body_missing_anticone(&mut batch, anticone)','self.db.write(batch)'])
trav=s('consensus/src/processes/traversal_manager.rs')
ordered('ordered_bfs',trav,['VecDeque::from_iter(tips)','visited = BlockHashSet','queue.pop_front()','is_dag_ancestor_of(current, block)','!return_anticone_only || !self.reachability_service.is_dag_ancestor_of(block, current)','output.push(current)','relations_store.get_parents(current)','visited.insert(parent)','queue.push_back(parent)'])
flow=s('protocol/flows/src/ibd/flow.rs')
trusted=within(flow,'    async fn sync_missing_trusted_bodies(', '    async fn sync_missing_block_bodies(')
ordered('all_trusted_task_join',trusted,['async_get_body_missing_anticone().await','sync_missing_trusted_bodies_no_headers(consensus, diesembodied_hashes).await?','async_clear_body_missing_anticone_set().await','diesembodied_hashes.chunks(IBD_BATCH_SIZE)','make_message!(','Payload::RequestBlockBodies','for &hash in chunk.iter()','Payload::BlockBody','async_get_header(hash)','if blk_body.is_empty()','validate_and_insert_trusted_block','async_get_ghostdag_data(hash)','virtual_state_task','try_join_all(jobs).await?'])
ordered('original_body_dependency',s('consensus/src/pipeline/body_processor/processor.rs'),['task_manager.try_begin(task_id)','process_body(task.block(), task.is_trusted())','task_manager.end','if res.is_err() || !task.requires_virtual_processing()','virtual_state_result_transmitter.send(res.clone())'])
ordered('body_status',s('consensus/src/pipeline/body_processor/processor.rs'),['fn process_body(','statuses_store.read().get(block.hash())','StatusInvalid => return Err(RuleError::KnownInvalid)','StatusHeaderOnly => {}','_ if status.has_block_body() => return Ok(status)','self.validate_body(block, is_trusted)','RuleError::BadMerkleRoot(_, _) | RuleError::MissingParents(_) | RuleError::PrunedBlock','self.commit_body(','Ok(BlockStatus::StatusUTXOPendingVerification)','fn validate_body(','validate_body_in_isolation','validate_body_in_context','validate_trusted_body_in_context','fn commit_body(','block_transactions_store.insert_batch','add_tip_batch','StatusUTXOPendingVerification','self.db.write(batch)'])
assert 'pub fn validate_trusted_body_in_context(self: &Arc<Self>, block: &Block) -> BlockProcessResult<()> {\n        self.check_coinbase_blue_score_and_subsidy(block)\n    }'in s('consensus/src/pipeline/body_processor/body_validation_in_context.rs')
assert 'fn requires_virtual_processing(&self) -> bool {\n        // Trusted blocks should not trigger virtual processing\n        self.is_ordinary()'in s('consensus/src/pipeline/deps_manager.rs')
assert 'pub const IBD_BATCH_SIZE: usize = 99;'in s('protocol/flows/src/ibd/streams.rs')
codec=(B/'utxo-persistence/codec.blood').read_text()
assert all(x in codec for x in ['MAX_IMAGE_BYTES: u64 = 1048576','MAX_ROWS: u64 = 256','MAX_SIDE_ROWS: u64 = 128','MAX_VALUE_BYTES: u64 = 65596'])
assert 'key[0] == 61'not in codec and 'BodyMissingAnticone'not in codec
v=(B/'archive-pruning-bundle-durable/codec.blood').read_text();assert 'MANIFEST_LEN:u64=453'in v and 'BodyMissingAnticone'not in v
r=json.loads(a.prior_catchup_receipt.read_text());assert sha(a.prior_catchup_receipt.read_bytes())=='c98cbfea4e20a5bcc26e2a558c007d4e2ab3d9a78ef1af5219c9269fff85742b'
def value(ids):return len(ids).to_bytes(8,'little')+b''.join(ids)
cases=[]
for c in r['cases']:
 ids=[bytes.fromhex(i['block_hash'])for i in c['responses']]
 assert len(ids)==len(set(ids))and len(ids)==len(c['missing_trusted_order'])
 b=value(ids);cases.append({'point':c['point'],'tip':c['tip'],'rows':c['missing_trusted_order'],'count':len(ids),'key_hex':'3d','predicted_value_bytes':len(b),'predicted_value_sha256':sha(b),'predicted_key_value_sha256':sha(b'\x3d'+b)})
b=value([]);cases.append({'label':'explicit empty marker, not deletion','count':0,'predicted_value_bytes':8,'predicted_value_sha256':sha(b),'predicted_key_value_sha256':sha(b'\x3d'+b)})
dup=value([bytes([5])*32,bytes([7])*32,bytes([5])*32]);cases.append({'label':'structurally serializable duplicate vector; owner refused','count':3,'predicted_value_bytes':len(dup),'predicted_value_sha256':sha(dup)})
out={'scope':'source inspection plus independent predicted encoding; no Blood/Rust compilation, prior archive not actual pending authority','upstream_commit':pin,'upstream_files':files,'blood_baseline_commit':baseline,'blood_files':blood_pins,'bincode_lib_sha256':sha((C/'src/lib.rs').read_bytes()),'bincode_config_sha256':sha((C/'src/config/mod.rs').read_bytes()),'bincode_ser_sha256':sha((C/'src/ser/mod.rs').read_bytes()),'source_markers':checks,'source_only_codec_predictions':cases,'bounded_lab_max_count':(65596-8)//32,'owner_contract_pins':{'consensus_header':sha(a.header_contract.read_bytes()),'storage_proposal':sha(a.storage_contract.read_bytes()),'verified_archival_catchup_review':sha(a.verified_catchup_owner.read_bytes())},'new_tests_executed':0,'actual_owner_missing':True,'new_state_write':False,'new_network':False}
assert not a.out.exists();a.out.write_text(json.dumps(out,indent=2)+'\n')
print('Exact source and predicted value oracle:',len(files),'Rust',len(blood_pins),'Blood;',len(checks),'ordered marker groups;',len(cases),'shape predictions; zero executable tests')
