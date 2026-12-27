"""Review original Rust trusted catchup behavior; offline genuine archive wire derivation.
No new Blood implementation, no actual new peer/network receive, no runtime status/import."""
from pathlib import Path
import argparse,ast,collections,gzip,hashlib,json,subprocess,sys
H=Path(__file__).resolve().parent;assert __debug__
p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--upstream',type=Path,required=True);p.add_argument('--work',type=Path,required=True);p.add_argument('--protoc',required=True);p.add_argument('--grpc-site',type=Path,required=True);p.add_argument('--receipt',type=Path,required=True);a=p.parse_args()
M=a.repo.resolve()/'blood-port';U=a.upstream.resolve();W=a.work.resolve();W.mkdir(parents=True,exist_ok=False);sha=lambda b:hashlib.sha256(b).hexdigest();hx=bytes.fromhex
pinned=json.loads((H/'source-pins.json').read_text())
for root,pins in ((M,pinned['blood_port']),(U,pinned['upstream'])):
 for name,h in pins.items():assert sha((root/name).read_bytes())==h,name
assert subprocess.check_output(['git','-C',str(U),'rev-parse','HEAD'],text=True).strip()==pinned['upstream_commit']
# Exact reviewed source spans and their source-level contracts.
def source(path):return (U/path).read_text()
def within(s,a,b):
 assert s.count(a)==1 and s.count(b)==1,(a,b)
 return s[s.index(a):s.index(b)]
def order(s,*tags):
 i=0
 for t in tags:
  j=s.find(t,i);assert j>=0,t;i=j+len(t)
flow=source('protocol/flows/src/ibd/flow.rs')
trusted=within(flow,'    async fn sync_missing_trusted_bodies(', '    async fn sync_missing_block_bodies(')
order(trusted,'async_get_body_missing_anticone()', 'self.sync_missing_trusted_bodies_no_headers', 'async_clear_body_missing_anticone_set()')
order(trusted,'diesembodied_hashes.chunks(IBD_BATCH_SIZE)', 'make_message!(', 'Payload::RequestBlockBodies','for &hash in chunk.iter()','Payload::BlockBody','async_get_header(hash)','if blk_body.is_empty()', 'validate_and_insert_trusted_block', 'async_get_ghostdag_data(hash)', 'virtual_state_task', 'try_join_all(jobs).await?')
ordinary=flow[flow.index('    async fn queue_block_processing_chunk('):];order(ordinary,'make_request!(', 'Payload::RequestBlockBodies','self.incoming_route.id()', 'for &expected_hash in chunk','Payload::BlockBody','async_get_header(expected_hash)','if blk_body.is_empty()', 'validate_and_insert_block(block).virtual_state_task')
assert 'pub const IBD_BATCH_SIZE: usize = 99;' in source('protocol/flows/src/ibd/streams.rs')
server=source('protocol/flows/src/v10/request_block_bodies.rs')
order(server,'dequeue_with_request_id!', 'Payload::RequestBlockBodies', 'for hash in hashes', 'async_get_block_body(hash)', 'make_response!(Payload::BlockBody, body.as_ref().into(), request_id)')
macros=source('protocol/p2p/src/common.rs');order(macros,'macro_rules! make_message','response_id: $crate::BLANK_ROUTE_ID','request_id: $crate::BLANK_ROUTE_ID','macro_rules! make_response','response_id: $response_id, request_id: 0','macro_rules! make_request','response_id: 0, request_id: $request_id')
router=source('protocol/p2p/src/core/router.rs');assert 'pub const BLANK_ROUTE_ID: u32 = 0' in router;order(router,'if msg.response_id != BLANK_ROUTE_ID','self.routing_map_by_id.read().get(&msg.response_id)','self.routing_map_by_type.read().get(&msg_type)')
reg=source('protocol/flows/src/v10/mod.rs');assert 'KaspadMessagePayloadType::BlockBody,' in reg
cons=source('consensus/src/consensus/mod.rs')
intrusive=within(cons,'    pub fn intrusive_pruning_point_store_writes(', '    fn get_and_verify_path_to_new_pruning_point(')
order(intrusive,'state.set_batch(&mut batch, virtual_state)','delete_all_tips(&mut batch)','init_with_pruning_point(&mut batch, new_pruning_point)','set_pruning_utxoset_stable_flag(&mut batch, false)','set_pruning_smt_stable_flag(&mut batch, false)','anticone(new_pruning_point, [syncer_sink].into_iter(), None)?','anticone.push(new_pruning_point)','set_body_missing_anticone(&mut batch, anticone)','self.db.write(batch)')
clear=within(cons,'    fn clear_body_missing_anticone_set(', '    fn pruning_point(');order(clear,'set_body_missing_anticone(&mut batch, vec![])','self.db.write(batch)')
assert 'BlockTask::Trusted { block: tb.block }'in cons
deps=source('consensus/src/pipeline/deps_manager.rs');assert 'fn requires_virtual_processing(&self) -> bool {\n        // Trusted blocks should not trigger virtual processing\n        self.is_ordinary()'in deps
body=source('consensus/src/pipeline/body_processor/processor.rs');order(body,'if res.is_err() || !task.requires_virtual_processing()', 'virtual_state_result_transmitter.send(res.clone())','fn process_body(', 'StatusInvalid => return Err(RuleError::KnownInvalid)', 'StatusHeaderOnly => {}','_ if status.has_block_body() => return Ok(status)', 'self.validate_body(block, is_trusted)', 'self.commit_body(', 'Ok(BlockStatus::StatusUTXOPendingVerification)', 'fn validate_body(', 'self.validate_body_in_isolation(block)?', 'self.validate_trusted_body_in_context(block)?','fn commit_body(', 'block_transactions_store.insert_batch', 'add_tip_batch', 'set_batch(&mut batch, hash, BlockStatus::StatusUTXOPendingVerification)', 'self.db.write(batch)')
assert 'RuleError::BadMerkleRoot(_, _) | RuleError::MissingParents(_) | RuleError::PrunedBlock' in body
context=source('consensus/src/pipeline/body_processor/body_validation_in_context.rs')
ordinary_context=within(context,'    pub fn validate_body_in_context(', '    pub fn validate_trusted_body_in_context(');order(ordinary_context,'check_parent_bodies_exist(block)?','check_coinbase_blue_score_and_subsidy(block)?','check_block_transactions_in_context(block)')
assert 'pub fn validate_trusted_body_in_context(self: &Arc<Self>, block: &Block) -> BlockProcessResult<()> {\n        self.check_coinbase_blue_score_and_subsidy(block)\n    }'in context
retain=source('consensus/src/model/stores/pruning_meta.rs');assert 'body_missing_anticone_blocks.read().optional().unwrap().unwrap_or(vec![])'in retain
blood=(M/'peer-ibd-session/session/session.blood').read_text()
batch=within(blood,'pub fn begin_body_batch(', '// Body Merkle parity is not full body consensus validation.')
assert 's.route' in batch and 'matches_body_root' in batch
# Build only tiny official protobuf modules, no Cargo, Blood or corpus copies.
proto=U/'protocol/p2p/proto';subprocess.check_call([a.protoc,'-I'+str(proto),'--python_out='+str(W),'p2p.proto','messages.proto'])
sys.dont_write_bytecode=True;sys.path[:0]=[str(W),str(a.grpc_site.resolve())]
import google.protobuf,messages_pb2 as ms,p2p_pb2 as pb
assert google.protobuf.__version__=='5.29.5'
desc=ms.KaspadMessage.DESCRIPTOR;assert [desc.fields_by_name[k].number for k in ('response_id','request_id','blockBody','requestBlockBodies','blockWithTrustedDataV4')]==[101,102,57,58,51]
assert list(pb.BlockBodyMessage.DESCRIPTOR.fields_by_name)==['transactions']
arc=U/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
with gzip.open(arc,'rt')as f:cfg=json.loads(next(f));rows=[json.loads(next(f))for _ in range(1053)]
assert cfg['skip_proof_of_work'] and cfg['blockrate']['pruning_depth']==450 and cfg['blockrate']['finality_depth']==200
hs=[r['header'] for r in rows];ids=[h['hash']for h in hs];byid={x:i for i,x in enumerate(ids)};assert len(byid)==len(ids)
# Pure exact independent canonical preimage functions from already verified
# original source oracle. Only these AST defs are loaded, no script execution.
def def_only(file,name,scope):
 tree=ast.parse(file.read_text());fs=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name==name];assert len(fs)==1
 exec(compile(ast.Module(body=fs,type_ignores=[]),str(file),'exec'),scope);return scope[name]
le=lambda n,w=8:int(n).to_bytes(w,'little')
canon=def_only(M/'kip21-smt-proof-stream/generate.py','canon',dict(le=le,hx=hx))
txpre=def_only(M/'cli-replay/replay_go_bodies.py','tx',dict(q=le,h=hx,var=lambda b:le(len(b))+b))
def keyed(data,key):return hashlib.blake2b(data,key=key,digest_size=32).digest()
assert all(keyed(canon(h),b'BlockHash').hex()==h['hash'] for h in hs)
parents=[[byid[x]for x in h['parentsByLevel'][0]]if h['parentsByLevel']else[] for h in hs]
past=[]
for i,ps in enumerate(parents):
 assert all(x<i for x in ps);b=1<<i
 for j in ps:b|=past[j]
 past.append(b)
def ancestor(x,y):return bool(past[y]&(1<<x))
# Original exact BFS anticone, append point last (intrusive store writes).
def roster(point,tip):
 q=collections.deque([tip]);seen={tip};out=[]
 while q:
  j=q.popleft()
  if ancestor(j,point):continue
  if not ancestor(point,j):out.append(j)
  for prev in parents[j]:
   if prev not in seen:q.append(prev);seen.add(prev)
 return out+[point]
ref=json.loads((M/'archive-retention-dependency-schedule/RUST-REFERENCE.json').read_text());rc=[x for x in ref['body_cases']if x['mode']==5];assert len(rc)==2 and not ref['actual_runtime_status'] and not ref['current_admission']
cases=[(x['point'],x['high'],roster(x['point'],x['high']))for x in rc];assert all(v==x['trusted_restore']for (_,_,v),x in zip(cases,rc));assert cases==[(206,657,[209,210,208,207,205,204,206]),(602,1052,[602])]
def serial(o):return o.SerializeToString(deterministic=True)
def header(h):
 q=pb.BlockHeader()
 for key in ('version','timestamp','bits','nonce','daaScore','blueScore'):setattr(q,key,h[key])
 for key in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment','pruningPoint'):getattr(q,key).bytes=hx(h[key])
 q.blueWork=hx(h['blueWork']).lstrip(b'\0');runs=[]
 for i,l in enumerate(h['parentsByLevel'],1):
  if runs and runs[-1][1]==l:runs[-1]=(i,l)
  else:runs.append((i,l))
 for end,ps in runs:
  z=q.parents.add(cumulativeLevel=end)
  for x in ps:z.parentHashes.add(bytes=hx(x))
 return q
def transaction(t):
 q=pb.TransactionMessage(version=t['version'],lockTime=t['lockTime'],gas=t['gas'],payload=hx(t['payload']),storage_mass=t['storageMass']);q.subnetworkId.bytes=hx(t['subnetworkId'])
 for x in t['inputs']:
  i=q.inputs.add(signatureScript=hx(x['signatureScript']),sequence=x['sequence'],compute_commit=x['sigOpCount']if t['version']==0 else x['computeBudget']);i.previousOutpoint.transactionId.bytes=hx(x['previousOutpoint']['transactionId']);i.previousOutpoint.index=x['previousOutpoint']['index']
 for x in t['outputs']:
  assert x['covenant']is None;v=q.outputs.add(value=x['value']);s=hx(x['scriptPublicKey']);v.scriptPublicKey.version=int.from_bytes(s[:2],'little');v.scriptPublicKey.script=s[2:]
 return q
def merkle(x):
 assert x
 while len(x)>1:x=[keyed(x[i]+(x[i+1]if i+1<len(x)else bytes(32)),b'MerkleBranchHash')for i in range(0,len(x),2)]
 return x[0]
def vi(n):
 b=bytearray()
 while n>=128:b.append(n&127|128);n>>=7
 b.append(n);return bytes(b)
def fld(n,b):return vi(n*8+2)+vi(len(b))+b
def scalar(n,v):return vi(n*8)+vi(v)if v else b''
def env(field,data,request=0,response=0):return fld(field,data)+scalar(101,response)+scalar(102,request)
# Verify old real isolated stream has seven full trusted field51, 43 header
# tails, and ordinary route-bound body57 frames only, no catchup response.
capture=json.loads((M/'archive-live-smt-ibd-state-loopback/ACTUAL-LIVE-SMT-STATE-IBD.json').read_text());assert capture['one_native_bidi_stream'] and not capture['current_admission'];events=capture['events'];oldmeta=json.loads((M/'archive-trusted-witness-loopback/FIXTURES.json').read_text());assert len(oldmeta['full_rows'])==7 and oldmeta['full_rows'][0]==206
typed={}
for i,e in enumerate(events):
 wire=hx(e['wire_hex']);assert len(wire)==e['wire_bytes'] and sha(wire)==e['wire_sha256'];q=ms.KaspadMessage.FromString(wire);assert serial(q)==wire and q.request_id==e['request_id'] and q.response_id==e['response_id'] and q.DESCRIPTOR.fields_by_name[q.WhichOneof('payload')].number==e['field']
 if e['field']==51:
  assert e['direction']=='recv' and q.request_id==q.response_id==0
  z=q.blockWithTrustedDataV4.block
  if z.transactions:typed[i]=z
assert len(typed)==7
observed={}
for (i,z),row in zip(typed.items(),oldmeta['full_rows']):
 h=hs[row];assert z.header==header(h)
 txs=[transaction(t)for t in rows[row]['transactions']];assert list(z.transactions)==txs
 assert merkle([keyed(txpre(t),b'TransactionHash')for t in rows[row]['transactions']]).hex()==h['hashMerkleRoot']
 observed[row]=dict(prior_actual_field51_event=i,prior_actual_field51_sha256=events[i]['wire_sha256'])
assert set(observed)==set(cases[0][2]) and oldmeta['full_rows']!=cases[0][2]
# Existing ordinary captured requests and responses actually used nonzero route.
ordinary_groups=[];group=None
for i,e in enumerate(events):
 if e['field']==58:
  assert e['direction']=='send' and e['request_id']>0 and e['response_id']==0
  if group:assert group['requested_count']==group['received_count']
  q=ms.KaspadMessage.FromString(hx(e['wire_hex']));group=dict(event=i,route=e['request_id'],requested_count=len(q.requestBlockBodies.hashes),received_count=0);ordinary_groups.append(group)
 if e['field']==57:
  assert group and e['direction']=='recv' and e['request_id']==0 and e['response_id']==group['route']>0;group['received_count']+=1
assert group['requested_count']==group['received_count'] and [g['requested_count']for g in ordinary_groups]==[99,16]
reports=[]
for point,tip,rr in cases:
 query0=ms.KaspadMessage();query77=ms.KaspadMessage(request_id=77)
 for q in (query0,query77):
  for i in rr:q.requestBlockBodies.hashes.add(bytes=hx(ids[i]))
 payload=bytes().join(fld(1,fld(1,hx(ids[i])))for i in rr)
 q0=serial(query0);q77=serial(query77);assert q0==env(58,payload) and q77==env(58,payload,request=77) and q0!=q77
 rs=[]
 for i in rr:
  txs=[transaction(t)for t in rows[i]['transactions']];assert txs
  leaf=[keyed(txpre(t),b'TransactionHash')for t in rows[i]['transactions']];root=merkle(leaf).hex();assert root==hs[i]['hashMerkleRoot']
  cb=rows[i]['transactions'][0];data=hx(cb['payload']);assert int.from_bytes(data[:8],'little')==hs[i]['blueScore'] and int.from_bytes(data[8:16],'little')==44_000_000_000
  nested=b''.join(fld(1,serial(t))for t in txs);body0=ms.KaspadMessage();body0.blockBody.transactions.extend(txs);body77=ms.KaspadMessage(response_id=77);body77.blockBody.transactions.extend(txs)
  w0,w77=serial(body0),serial(body77);assert w0==env(57,nested) and w77==env(57,nested,response=77) and w0!=w77
  rs.append(dict(row=i,block_hash=ids[i],canonical_header_sha256=sha(canon(hs[i])),body_merkle_root=root,tx_count=len(txs),body57_route0_sha256=sha(w0),body57_route77_sha256=sha(w77),**observed.get(i,{})))
 assert [a0['row']for a0 in rs]==rr
 reports.append(dict(point=point,tip=tip,missing_trusted_order=rr,request58_route0_sha256=sha(q0),request58_route77_sha256=sha(q77),request58_route0_bytes=len(q0),responses=rs,all_original_transactions_and_merkle_exact=True,actual_new_wire_capture=False))
report=dict(scope='Source-only review of stable v2.3.0 trusted catchup restore; no actual status, native test or new wire claim',pinned_source_manifest_sha256=sha((H/'source-pins.json').read_bytes()),upstream_commit=pinned['upstream_commit'],reviewed_blood_main=pinned['reviewed_blood_main'],verified_upstream_files=len(pinned['upstream']),verified_blood_input_files=len(pinned['blood_port']),canonical_original_headers=len(rows),cases=reports,prior_observed_trusted_full_order=oldmeta['full_rows'],prior_observed_ordinary_batches=ordinary_groups,prior_observed_trusted_field51_frames=len(observed),reconstructed_only_body57_frames=8,reconstructed_only_request58_frames=2,new_actual_wire_frames=0,current_admission=False,current_authority=False,no_state_write=True)
a.receipt.write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
print('PASS source-only review:',len(rows),'original header identities; exact original p206/p602 catchup order, 7 prior captured trusted full entries cross-checked, 2 reconstructed route0 requests + 8 body57 responses; old routed ordinary 99+16 verified, no new peer/current authority')
