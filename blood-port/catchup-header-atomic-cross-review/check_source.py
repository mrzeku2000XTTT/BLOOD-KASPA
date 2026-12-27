#!/usr/bin/env python3
"""Read-only source cross review and additional predicted negative controls.
Does not compile or execute Blood/Rust, does not mutate prior stores."""
from pathlib import Path
import argparse,hashlib,json,subprocess,struct
p=argparse.ArgumentParser()
for n in ('rust','blood-repo','cross','strict','pending','prior-reference','raw-full-records'):p.add_argument('--'+n,type=Path,required=True)
p.add_argument('--out',type=Path,required=True);a=p.parse_args()
sha=lambda x:hashlib.sha256(x).hexdigest()
pin='2607c4629fe3eddad4e957247c6955358fc96e04'
assert subprocess.check_output(['git','-C',str(a.rust),'rev-parse','HEAD'],text=True).strip()==pin
paths=['protocol/flows/src/ibd/flow.rs','consensus/src/consensus/mod.rs','consensus/src/processes/pruning.rs','consensus/src/model/stores/pruning_samples.rs','consensus/src/pipeline/deps_manager.rs','consensus/src/pipeline/header_processor/processor.rs','consensus/src/pipeline/body_processor/processor.rs','consensus/core/src/header.rs','database/src/registry.rs']
sources={}
for n in paths:
 b=(a.rust/n).read_bytes();assert b==subprocess.check_output(['git','-C',str(a.rust),'show',pin+':'+n]);sources[n]=sha(b)
def verify_package(d):
 m=d/'PACKAGE-SHA256.txt'
 for z in m.read_text().splitlines():
  h,n=z.split('  ');assert sha((d/n).read_bytes())==h,n
 return sha(m.read_bytes())
crosspin=verify_package(a.cross);strictpin=verify_package(a.strict);pendingpin=verify_package(a.pending)
head=subprocess.check_output(['git','-C',str(a.blood_repo),'rev-parse','FETCH_HEAD'],text=True).strip()
manifest=subprocess.check_output(['git','-C',str(a.blood_repo),'show',head+':blood-port/archive-received-row211-cross-owner/PACKAGE-SHA256.txt'])
assert sha(manifest)==crosspin
# Verify exact original ordering and gate details.
def src(n):return(a.rust/n).read_text()
def section(s,b,e):assert s.count(b)==1 and s.count(e)==1;return s[s.index(b):s.index(e)]
def ordered(s,x):
 i=0
 for n in x:
  k=s.find(n,i);assert k>=0,n;i=k+len(n)
flow=section(src(paths[0]),'    async fn pruning_point_catchup(', '    async fn ibd_with_headers_proof(')
ordered(flow,['self.sync_headers(consensus, syncer_sink, highest_known_syncer_chain_hash, relay_block).await?','consensus.async_intrusive_pruning_point_update(syncer_pp, syncer_sink).await?','consensus.async_validate_pruning_points(syncer_sink).await?','Ok(consensus.async_pruning_point().await)'])
v=section(src(paths[1]),'    fn validate_pruning_points(', '    fn is_chain_ancestor_of(')
ordered(v,['headers_selected_tip_store.read().get().unwrap().hash','pruning_point_and_index().unwrap()','is_valid_pruning_point(synced_pruning_point, hst)','is_valid_pruning_point(synced_pruning_point, syncer_virtual_selected_parent)','are_pruning_points_in_valid_chain(synced_pruning_point, synced_pp_index, syncer_virtual_selected_parent)'])
pre=section(src(paths[1]),'    fn get_and_verify_path_to_new_pruning_point(', '    fn validate_transaction_for_non_contextual_masses(')
ordered(pre,['updating pruning samples for individual blocks is not harmful','pruning_points_on_path_to_syncer_sink(old_pruning_point, syncer_sink)','pruning_points_to_add.pop_back()','pruning_points_to_add.front()'])
r=src(paths[2])
ordered(r,['pub fn is_valid_pruning_point','is_chain_ancestor_of(pp_candidate, tip)','is_pruning_point_in_pruning_depth(tip_bs, pp_candidate, self.pruning_depth)','pub fn pruning_points_on_path_to_syncer_sink','forward_chain_iterator(pruning_point, syncer_sink, true).skip(1)','expected_header_pruning_point','reply.pruning_point != current_header.pruning_point','pruning_samples_store.insert(current, reply.pruning_sample).idempotent().unwrap()','pub fn are_pruning_points_in_valid_chain','pruning_points_on_path_to_syncer_sink(synced_pruning_point, syncer_sink)?','expected_pps_queue.pop_front()','for idx in (0..=synced_pp_index).rev()','past_pruning_points_store.get(idx)','expected_pp != pp','idx == 0','pp != self.genesis_hash'])
assert 'PruningSamples = 29,' in src(paths[8])
ordered(src(paths[3]),['DbPruningSamplesStore','CachedDbAccess<Hash, Hash, BlockHasher>','DatabaseStorePrefixes::PruningSamples.into()','impl PruningSamplesStore for DbPruningSamplesStore','if self.access.has(hash)?','DirectDbWriter::new(&self.db)'])
d=src(paths[4]);ordered(d,['pub fn register(','pending.entry(hash)','tasks.push_back','pub fn try_begin(','for parent in header.direct_parents().iter()','parent_task.dependent_tasks.push(task_id)','tasks.front_mut().unwrap().task.take()','pub fn end<F>','tasks.pop_front()','if entry.get().tasks.is_empty() { entry.remove().dependent_tasks } else { vec![task_id] }','callback(task, internal_task.block_result_transmitter, internal_task.virtual_state_result_transmitter)'])
h=src(paths[5]);ordered(h,['fn queue_block(','self.process_header(&task)','if res.is_err() || task.block().is_header_only()','block_result_transmitter.send(res.clone())','virtual_state_result_transmitter.send(res.clone())','self.body_sender','send(BlockProcessingMessage::Process(task, block_result_transmitter, virtual_state_result_transmitter))'])
b=src(paths[6]);ordered(b,['fn queue_block(','self.process_body(task.block(), task.is_trusted())','if res.is_err() || !task.requires_virtual_processing()','virtual_state_result_transmitter.send(res.clone())'])
prior=json.loads(a.prior_reference.read_text());case={}
for x in prior['reports']:
 n=x['case']['label']
 if n in ['aligned_flags_000','catchup_failure_46','catchup_failure_42','catchup_failure_10']:
  case[n]={'local':x['case']['local'],'peer':x['case']['peer'],'expected':x['expected']}
assert case['catchup_failure_42']['expected']['events']==[1,30,32,46,42]
assert case['catchup_failure_42']['expected']['point']==402 and case['catchup_failure_42']['expected']['flags']==[0,0,0] and case['catchup_failure_42']['expected']['success']==0
assert case['catchup_failure_46']['expected']['point']==206 and case['catchup_failure_46']['expected']['flags']==[1,1,1]
# Additional synthetic strict-decode controls derived from actual original
# serializer bytes. Not calling existing controls, no raw output.
raw=a.raw_full_records.read_bytes();assert sha(raw)=='32ec486492d4e69d2366be78425b83c0fa240c31f6ddd3abfdc5a27b6430afb6'
forms=dict(l.split('=',1)for l in raw.decode().splitlines())
header=bytes.fromhex(forms['HEADER211']);assert sha(header)=='295febd49e05c100e10c4d8f62dc914be3743e1f39debf9e97513c32963d358e'
le=lambda n,w=8:int(n).to_bytes(w,'little')
def parse_layout(data):
 pos=34;n=int.from_bytes(data[pos:pos+8],'little');pos+=8;rs=[];levels=[];prev=0
 for _ in range(n):
  start=pos;end=data[pos];count=int.from_bytes(data[pos+1:pos+9],'little');pos+=9;ids=data[pos:pos+count*32];pos+=count*32
  assert end>prev and count>0
  rs.append((start,pos,end,count,ids));levels.extend([le(count)+ids]*(end-prev));prev=end
 roots=data[pos:pos+96];pos+=96;ts,bits,nonce,daa=struct.unpack('<QIQQ',data[pos:pos+28]);pos+=28
 work=data[pos:pos+24][::-1].lstrip(b'\0');pos+=24;score=data[pos:pos+8];pos+=8;pp=data[pos:pos+32];pos+=32
 level=data[pos];pos+=1;assert pos==len(data)
 canon=data[32:34]+le(len(levels))+b''.join(levels)+roots+struct.pack('<QIQQ',ts,bits,nonce,daa)+score+le(len(work))+work+pp
 assert hashlib.blake2b(canon,key=b'BlockHash',digest_size=32).digest()==data[:32]
 return rs,canon,level
runs,pre,level=parse_layout(header);assert [x[2]for x in runs]==[1,3,4,5,7]
# Split an actual repeated parent run into two adjacent equal runs,
# preserving the expanded canonical header AND PoW-relevant hash.
start,end,cumulative,n,ids=runs[1]
split=bytes([2])+le(n)+ids+bytes([3])+le(n)+ids
nonminimal=header[:34]+le(len(runs)+1)+header[42:start]+split+header[end:]
other,pre2,lvl2=parse_layout(nonminimal);assert pre2==pre and lvl2==level and sha(nonminimal)!=sha(header)
assert other[1][4]==other[2][4] and other[1][2]==2 and other[2][2]==3
controls=[{'name':'nonminimal_same_hash_split_repeated_run','bytes':len(nonminimal),'sha256':sha(nonminimal),'expanded_canonical_preimage_sha':sha(pre2),'same_original_header_hash':True,'expected_strict_structural':'refuse adjacent equal runs','expected_exact_public_reader':'refuse','basis':'source-derived mutation and canonical arithmetic only'}]
# Actual original has three blues, zero reds; exercise uncovered red branch.
gd=bytes.fromhex(forms['GD_RAW_0']);bln=int.from_bytes(gd[64:72],'little');assert bln==3
blues=[gd[72+32*i:104+32*i]for i in range(bln)];redpos=72+32*bln
assert int.from_bytes(gd[redpos:redpos+8],'little')==0
mp=redpos+8;mn=int.from_bytes(gd[mp:mp+8],'little');assert mn==4
ids=[gd[mp+8+34*i:mp+40+34*i] for i in range(mn)]
outside=next(x for x in ids if x not in blues)
def replace_red(xs):return gd[:redpos]+le(len(xs))+b''.join(xs)+gd[redpos+8:]
for name,xs,allow in [('red_blue_overlap',[blues[0]],False),('duplicate_distinct_red',[outside,outside],False),('one_distinct_red',[outside],True)]:
 w=replace_red(xs);assert (len(xs)==len(set(xs)) and not(set(xs)&set(blues)))==allow
 controls.append({'name':name,'bytes':len(w),'sha256':sha(w),'expected_strict_structural':'accept shape only' if allow else 'refuse','expected_exact_public_reader':'refuse','basis':'synthetic new red vector, original row211 has no reds'})
limit=gd[:redpos]+le(257)+gd[redpos+8:]
controls.append({'name':'oversized_red_count','bytes':len(limit),'sha256':sha(limit),'expected_strict_structural':'refuse before allocation','expected_exact_public_reader':'refuse'})
out={'scope':'source read-only and predicted controls only; no newly run executable or state mutation','original_commit':pin,'published_head_containing_cross':head,'original_source_pins':sources,'source_package_manifest_pins':{'row211_cross':crosspin,'strict_decoder':strictpin,'pending_owner':pendingpin},'prior_modeled_original_report_sha256':sha(a.prior_reference.read_bytes()),'prior_modeled_cases':case,'prior_original_serializer_raw_sha256':sha(raw),'additional_predicted_controls':controls,'executed_new_Blood_tests':0,'executed_new_original_tests':0,'state_writes':False,'network':False}
assert not a.out.exists();a.out.write_text(json.dumps(out,indent=2)+'\n')
print('Cross review: exact original source and package pins, 4 prior modeled cases, 5 additional predicted controls; NO new executable test')
