#!/usr/bin/env python3
"""Recreated after cloud reset: canonical archived TN10 source to approximate
wire chronology. No current-state authority, no actual peer packets, no keys.
Uses only exact independently checked original public source bytes."""
from pathlib import Path
import argparse, ast, base64, gzip, hashlib, importlib.util, json, runpy, shutil, struct, subprocess
sha=lambda b:hashlib.sha256(b).hexdigest()
hx=bytes.fromhex
PINS={'tn10-transaction-evidence/generate_vectors.py':'1c60d0e3953e71a5e533a7f80547695b930b662fcf9b932a5d4de6f26ee53158',
'peer-block-body-transport/verify_block.py':'51e9bfa55ac37dc5f194f0b1ba1001366e4c3cfdbd534316b54414e50223ab3a',
'peer-header-transport/verify_headers.py':'8ed9a967957bf7700147c4219f845f12ff23664ebbcd4547b530ae8d8af851dc',
'block-body-validation/generate.py':'d94eb460790fb99d6c5b78bb0a158f273d04c62b00e7ebcb86492593b42974ea'}
def record(d,w):return struct.pack('<BI',d,len(w))+w
def header_pack(frames):return b'KBNHDR01'+struct.pack('<H',len(frames))+b''.join(record(d,w)for d,w in frames)
def body_pack(headers,frames):
 return b'KBNBOD01'+struct.pack('<H',len(headers))+b''.join(struct.pack('<I',len(h))+h for h in headers)+struct.pack('<H',len(frames))+b''.join(record(d,w)for d,w in frames)
def extract_original_body(bp):
 root=bp/'tn10-transaction-evidence';m=(root/'checkpoints/manifest.json').read_bytes()
 x=json.loads(m)['files']['public-body-source.json'];assert x['sha256']=='14ee3f2d5d64ebdab0d2a10c1ffc2b38e3eadcb6f1ed9f41e0c1b26e63cf3801'
 data=[]
 for c in x['chunks']:
  p=root/'checkpoints'/c['file'];a=p.read_bytes();assert len(a)==c['bytes'] and sha(a)==c['sha256'];data.append(a)
 packed=base64.b64decode(b''.join(data));assert len(packed)==x['compressed_bytes']and sha(packed)==x['compressed_sha256']
 original=gzip.decompress(packed);assert len(original)==x['bytes'] and sha(original)==x['sha256']
 return json.loads(original)
def generate(src,root,protoc):
 bp=src/'blood-port'
 for n,v in PINS.items():assert sha((bp/n).read_bytes())==v,n
 mf=(bp/'tn10-public-capture24-adapter/fixture-manifest.json').read_bytes();m=json.loads(mf)
 roster=root/'split/consumer/expanded24.roster';raw=roster.read_bytes();assert sha(raw)==m['files'][roster.name]['sha256']
 look=m['reference_pin'];assert look=='19c65ac72d3315d322f8900d7b04e527a4eabe5e582981f5b0e73e1c575a37e2'
 pos=10;rows=[]
 for _ in range(int.from_bytes(raw[8:10],'little')):
  pin=raw[pos:pos+32].hex();stamp,n=struct.unpack_from('<QH',raw,pos+32);pos+=42
  for _ in range(n):
   h=raw[pos:pos+32];ln=struct.unpack_from('<I',raw,pos+32)[0];pos+=36
   if pin==look:rows.append((h,raw[pos:pos+ln]))
   pos+=ln
 assert pos==len(raw)and len(rows)==24
 br=runpy.run_path(str(bp/'block-body-validation/generate.py'),run_name='body_oracle')
 bc=runpy.run_path(str(bp/'peer-block-body-transport/verify_block.py'),run_name='body_codec')
 spec=importlib.util.spec_from_file_location('header_oracle',bp/'peer-header-transport/verify_headers.py');hc=importlib.util.module_from_spec(spec);spec.loader.exec_module(hc)
 nodes=ast.parse((bp/'tn10-transaction-evidence/generate_vectors.py').read_text()).body
 fn=next(v for v in nodes if isinstance(v,ast.FunctionDef)and v.name=='parse');scope={'full':br['full']};exec(compile(ast.Module(body=[fn],type_ignores=[]),str(bp/'tn10-transaction-evidence/generate_vectors.py'),'exec'),scope)
 schema=bp/'tn10-native-catalog-extension/proto'
 prior=json.loads((bp/'tn10-frontier-relay-intake/source-receipt.json').read_text())['rust_sources']
 for name in ('messages.proto','p2p.proto'):assert sha((schema/name).read_bytes())==prior['protocol/p2p/proto/'+name]
 def pb(kind,t):return subprocess.check_output([protoc,'-I'+str(schema),'--encode=protowire.'+kind,'messages.proto'if kind=='KaspadMessage'else'p2p.proto'],input=t.encode('ascii'))
 heads={}
 for i in range(11,22):
  h,b=rows[i];x=hc.parse_preimage(b);assert hc.digest(b)==h and hc.make_preimage(x)==b;heads[i]=x
 def hid(i,n):return hc.hash_text(n,rows[i][0])
 def msg(t):return pb('KaspadMessage',t)
 def chunk(idx,route):return msg('blockHeaders {'+' '.join('blockHeaders {'+hc.header_text(heads[i])+'}'for i in idx)+'} response_id:'+str(route))
 def header(i):return pb('BlockHeader',hc.header_text(heads[i]))
 assert rows[11][0].hex()=='6d95717960b92b4ad928c3b5a19212d50f0750c7b663f67489b1d75e45672fd0'
 assert rows[18][0].hex()=='c1e3c35e85f7793fe09f8fd70030269fb59a57244fab159503452570b15f7461'
 assert rows[21][0].hex()=='412496c3d613497efc49a66760e9d8d2be7eb8ab5070ecd3dafdb54796d5c5f8'
 for i in range(12,19):assert heads[i]['levels'][0]==[rows[i-1][0]]
 assert rows[18][0] in heads[21]['levels'][0]
 ack=msg('requestNextHeaders {}')
 hs=header_pack([(0,msg('…1589 tokens truncated…putedBodyStateCommitments=>17,.DurableCurrentTn10Authority=>18}
}
priv fn stage_code(s:Stage)->u64{match s{.BeforeSink=>0,.AfterSink=>1,.BeforeRelay=>2,.AfterRelay=>3,.BeforeOrphans=>4,.AfterOrphans=>5}}
priv fn step_code(s:kaspa.postbody.Step)->u8{match s{.Proof=>1,.TrustedProofData=>2,.Headers=>3,.PruningConsistency=>4,.StagingTimestamp=>5,.StagingPoint=>6,.StagingCommit=>7,.IntrusivePruningUpdate=>8,.TrustedMissingBodies=>9,.SmtState=>10,.UtxoSet=>11,.SinkBodies=>12,.RelayBodies=>13,.OrphanResults=>14}}
priv fn current_source_header(v:kaspa.tn10_node_startup.View,id:[u8])->Option<kaspa.tn10_bundle.Input>{
 let st=kaspa.tn10_node_startup.query(v)?;let p=kaspa.tn10_sync_progress.progress(st)
 for row in kaspa.tn10_sync_progress.current_inputs(p){if row.id==id{return .Some(row.clone())}}
 .None
}
priv fn has(ids:[Vec<u8>],id:[u8])->bool{for x in ids{if x==id{return true}};false}
priv fn verify_scope(v:kaspa.tn10_node_startup.View,s:kaspa.postbody.Scope,ids:[Vec<u8>],genesis:[u8],root:[u8])->bool{
 if s.protocol!=10&&s.protocol!=11{return false}
 for a in [s.generation.clone(),s.source.clone(),s.lifecycle.clone(),s.pruning.clone(),s.highest_known.clone(),s.sink.clone(),s.relay.clone()]{if a.len()!=32{return false}}
 if ids.len()==0{return s.pruning==genesis&&s.commitment==.Some(cp(root))&&s.highest_known==genesis&&s.sink==genesis&&s.relay==genesis}
 for id in [s.highest_known.clone(),s.sink.clone(),s.relay.clone()]{if id!=genesis&&!has(ids,id){return false}}
 // A non-local pruning point is only its observed declared reference and
 // optional source header root, never independently adopted authority.
 for id in ids{
   let .Some(r)=current_source_header(v,id) else{return false};let .Some(h)=kaspa.header.parse_preimage(r.preimage) else{return false}
   if h.pruning_point!=s.pruning{return false}
 }
 if s.pruning==genesis{return s.commitment==.Some(cp(root))}
 if current_source_header(v,s.pruning) is .Some(r){let .Some(h)=kaspa.header.parse_preimage(r.preimage) else{return false};return s.commitment==.Some(h.utxo_commitment.clone())}
 s.commitment.is_none()
}
// Exact previous body reference roster from actual durable source item;
// no independent accepted-past membership or signature authority assumed.
priv fn requirement(v:kaspa.tn10_node_startup.View,entry:kaspa.tn10_ibd_current_batch.Entry,mut bytes:Vec<u8>)->Result<u64,Error>{
 let id=entry.bound.id.clone();let .Ok(q)=kaspa.tn10_node_startup.candidate(v,id) else{return .Err(.Binding)}
 if q.local_status!=.MissingAuthenticatedStatus||q.admitted_current||q.row.write_allowed||q.row.live_admission_allowed||
 q.row.row!=entry.ordinal||q.row.declared_utxo!=entry.bound.declared_root||q.row.selected_parent!=entry.bound.selected||q.write_blocked.barriers!=entry.bound.barriers||
 !q.write_blocked.barriers.contains(.RootAuthenticatedAcceptedPastUtxos)||!q.write_blocked.barriers.contains(.ContextualTransactionRules)||!q.write_blocked.barriers.contains(.DurableCurrentTn10Authority){return .Err(.Binding)}
 bytes.push_u64_le(entry.ordinal);for a in [id.clone(),q.row.declared_utxo.clone(),q.row.declared_sequence.clone(),entry.bound.body_root.clone()]{bytes.push_bytes(a)}
 optional(mut bytes,entry.bound.selected);bytes.push(if entry.bound.selected_authority{1}else{0});bytes.push(if entry.bound.parent_matches_local_tip{1}else{0})
 let auth=kaspa.tn10_node_startup.local_authority(v);ids_blob(mut bytes,q.ancestry.direct_ids)
 for p in q.ancestry.direct_ids{bytes.push(if kaspa.tn10_local_authority.local_status(auth,p)==.AuthenticatedLocalGenesisBody{1}else{0})}
 ids_blob(mut bytes,q.ancestry.unresolved_external_frontier);bytes.push_u64_le(q.write_blocked.barriers.len());for b in q.write_blocked.barriers{bytes.push(barrier_code(b))}
 if !entry.bound.body_isolated{if entry.bound.body_digest.is_some(){return .Err(.Body)};bytes.push(0);return .Ok(0)}
 let .Some(e)=q.row.body else{return .Err(.Body)}
 if !(e.outcome is .Accepted(_))||e.root!=entry.bound.body_root||e.block_id!=id||entry.bound.body_digest!=.Some(e.body_digest.clone()){return .Err(.Body)}
 let .Some(st)=kaspa.tn10_node_startup.query(v) else{return .Err(.Binding)}
 let found:Option<kaspa.node_candidates.Item>=.None
 for item in kaspa.node_candidates.items(kaspa.tn10_sync_progress.catalog_view(st)){
  if item.id==id&&item.kind==.BodyIsolated&&item.row==q.row.row&&item.source_pin==entry.bound.source{if found.is_some()||item.current_admission_allowed{return .Err(.Binding)};found=.Some(item.clone())}
 }
 let .Some(item)=found else{return .Err(.Body)}
 let .Ok(r)=kaspa.tn10_tx_roster.review(item.header,id,item.body) else{return .Err(.Body)}
 if r.block_id!=id||r.declared_root!=entry.bound.declared_root||r.body_root!=e.root||r.txids!=e.tx_ids||r.full_hashes!=e.full_hashes||r.needs.len()!=e.references.len(){return .Err(.Body)}
 bytes.push(1);bytes.push_bytes(e.body_digest);bytes.push_u64_le(r.txids.len());for i in 0..r.txids.len(){bytes.push_bytes(r.txids[i]);bytes.push_bytes(r.full_hashes[i])}
 bytes.push_u64_le(r.needs.len());bytes.push_u64_le(r.unique_inputs)
 for i in 0..r.needs.len(){let a=r.needs[i];let b=e.references[i]
  if a.ordinal!=b.ordinal||a.input!=b.input_index||a.txid!=b.spending_tx_id||a.previous_id!=b.previous_id||a.previous_index!=b.previous_index{return .Err(.Body)}
  bytes.push_u64_le(a.ordinal);bytes.push_u64_le(a.input);bytes.push_bytes(a.txid);bytes.push_bytes(a.full_hash);bytes.push_bytes(a.previous_id);bytes.push_u32_le(a.previous_index)
 }
 .Ok(r.needs.len())
}
priv fn stamp(v:kaspa.tn10_node_startup.View,s:kaspa.postbody.Scope,ids:[Vec<u8>])->Result<Stamp,Error>{
 if ids.len()>32{return .Err(.Bounds)}
 let .Ok(r)=kaspa.tn10_node_startup.readiness(v) else{return .Err(.Binding)}
 if !r.clean_shutdown||!r.genesis_checkpoint_verified||r.local_known_status_rows!=1||r.synced||r.current_admission_allowed||r.current_active_utxo||r.genesis.current_history_authenticated{return .Err(.Binding)}
 let .Some(st)=kaspa.tn10_node_startup.query(v) else{return .Err(.Binding)}
 let life=kaspa.tn10_node_startup.startup_digest(v);let gen=kaspa.tn10_sync_progress.generation_digest(st);let cat=kaspa.tn10_sync_progress.catalog_digest(st)
 let p=kaspa.tn10_sync_progress.progress(st);let .Ok(ss)=kaspa.tn10_sync_progress.inspect(p) else{return .Err(.Binding)}
 if s.lifecycle!=life||s.generation!=gen||s.source!=ss.source_pin{return .Err(.Stale)}
 if !verify_scope(v,s,ids,r.genesis.genesis_id,r.genesis.empty_utxo_root){return .Err(.Scope)}
 let .Ok(pair)=kaspa.tn10_commit_gate.genesis_pair(v) else{return .Err(.Binding)}
 let need=cp(b"KBPBREQ1");let batch=cp(b"KBPBGEN0");let iso:u64=0;let refs:u64=0
 if ids.len()>0{
  let .Ok(b)=kaspa.tn10_ibd_current_batch.review(v,kaspa.tn10_commit_gate.Pins{lifecycle:life.clone(),generation:gen.clone(),catalog:cat.clone()},ids,pair.image,pair.wal) else{return .Err(.Binding)}
  if b.plan_issued||b.state_written||b.current_admission_allowed||b.entries.len()!=ids.len(){return .Err(.CurrentAuthority)}
  batch=b.receipt_pin.clone();need.push_bytes(batch);need.push_u64_le(b.entries.len())
  for e in b.entries{let n=requirement(v,e,mut need)?;if e.bound.body_isolated{iso+=1};if n>131072-refs{return .Err(.Bounds)};refs+=n}
 }else{batch.push_bytes(r.genesis.genesis_id);batch=sha(batch);need.push_bytes(batch);need.push_u64_le(0)}
 let req=sha(need);let o=cp(b"KBPBSTP1")
 for a in [scope_pin(s),cat.clone(),r.genesis.genesis_id.clone(),r.genesis.empty_utxo_root.clone(),sha(pair.image),sha(pair.wal),batch.clone(),req.clone()]{o.push_bytes(a)}
 .Ok(Stamp{pin:sha(o),batch:move batch,requirements:move req,genesis:r.genesis.genesis_id.clone(),catalog:move cat,entries:ids.len(),isolated:iso,refs:refs})
}
pub fn begin(v:kaspa.tn10_node_startup.View,s:kaspa.postbody.Scope,ids:[Vec<u8>])->Result<Ticket,Error>{
 let st=stamp(v,s,ids)?;let a:Vec<Vec<u8>>=[];for x in ids{a.push(x.clone())};.Ok(Ticket{scope:s.clone(),ids:move a,stamp:move st,acks:[],failed:false})
}
pub fn checkpoint(mut t:Ticket,v:kaspa.tn10_node_startup.View,p:Stage)->Result<(),Error>{
 if t.failed||t.acks.len()!=stage_code(p)||t.acks.len()>=6{t.failed=true;t.acks=[];return .Err(.Order)}
 let .Ok(s)=stamp(v,t.scope,t.ids) else{t.failed=true;t.acks=[];return .Err(.Stale)}
 if s.pin!=t.stamp.pin{t.failed=true;t.acks=[];return .Err(.Stale)}
 t.acks.push(s.pin.clone());.Ok(())
}
pub fn pending(t:Ticket)->Pending{Pending{completed_boundaries:t.acks.len(),invalidated:t.failed,current_complete_allowed:false,state_written:false}}
// Canonical wire links must agree with the actual persisted source and
// *isolated* body catalog. Absence of isolation is not an accepted absence.
priv fn check_header(v:kaspa.tn10_node_startup.View,w:kaspa.peerheader.HeaderWitness)->bool{
 let .Some(r)=current_source_header(v,w.hash) else{return false};r.preimage==w.canonical
}
priv fn digest_body(id:[u8],b:kaspa.peerblockbody.BodyWitness)->Vec<u8>{let a=cp(b"BTN10BODY1");a.push_bytes(id);a.push_u64_le(b.transactions.len());for tx in b.transactions{blob(mut a,tx.canonical)};sha(a)}
priv fn check_link(v:kaspa.tn10_node_startup.View,l:kaspa.bodycapture.Link)->bool{
 if !check_header(v,l.expected_header)||l.mode!=.OrdinaryBodies{return false}
 let id=l.expected_header.hash.clone();let .Ok(q)=kaspa.tn10_node_startup.candidate(v,id) else{return false};let .Some(b)=q.row.body else{return false}
 if !(b.outcome is .Accepted(_))||q.write_blocked.barriers.contains(.BoundBody)||b.block_id!=id||b.root!=l.body.hash_merkle_root||b.body_digest!=digest_body(id,l.body)||l.body.transactions.len()!=b.tx_ids.len()||b.full_hashes.len()!=b.tx_ids.len(){return false}
 for i in 0..l.body.transactions.len(){let tx=l.body.transactions[i];if tx.id!=b.tx_ids[i]||tx.full_hash!=b.full_hashes[i]{return false}}
 true
}
priv fn cover(mut out:Vec<Vec<u8>>,id:[u8],g:[u8]){if id!=g&&!out.contains(cp(id)){out.push(cp(id))}}
priv fn pass_pin(v:kaspa.tn10_node_startup.View,p:kaspa.postbody.Pass,mut covered:Vec<Vec<u8>>,g:[u8])->Result<Vec<u8>,Error>{
 let o=cp(b"KBPBPAS1");o.push_bytes(p.target);o.push_u64_le(p.query_ms);o.push_u64_le(p.receipt_ms);o.push_u64_le(p.outside_header_capture);ids_blob(mut o,p.reported_hashes)
 for id in p.reported_hashes{cover(mut covered,id,g)}
 if p.wire is .Some(w){
  o.push(1);let records=kaspa.bodycapture.observation_records(w);o.push_u64_le(records.len());for r in records{o.push(if r.incoming{1}else{0});o.push_u64_le(r.monotonic_ms);blob(mut o,r.bytes)}
  let links=kaspa.bodycapture.observation_links(w);if links.len()!=p.reported_hashes.len(){return .Err(.Body)}
  o.push_u64_le(links.len());for i in 0..links.len(){let l=links[i];if l.expected_header.hash!=p.reported_hashes[i]||!check_link(v,l){return .Err(.Body)};o.push_bytes(l.expected_header.hash);o.push_bytes(digest_body(l.expected_header.hash,l.body))}
 }else{if p.reported_hashes.len()!=0{return .Err(.Body)};o.push(0)}
 .Ok(sha(o))
}
priv struct Pins{header:Vec<u8>,sink:Vec<u8>,relay:Vec<u8>,orphans:Vec<u8>,transcript:Vec<u8>}
priv fn content(v:kaspa.tn10_node_startup.View,t:Ticket,r:kaspa.postbody.Review)->Result<Pins,Error>{
 let s=kaspa.postbody.reviewed_scope(r);let sum=kaspa.postbody.summary(r)
 if !eq_scope(t.scope,s)||!sum.structural_pass_sequence_complete||!sum.snapshot_observations_only||sum.local_missing_index_authenticated||sum.actual_orphan_validation_authenticated||sum.independently_adopted_pruning||sum.state_import_allowed||sum.current_complete_allowed||sum.synced{return .Err(.Scope)}
 let covered:Vec<Vec<u8>>=[];for x in [s.highest_known.clone(),s.sink.clone(),s.relay.clone()]{cover(mut covered,x,t.stamp.genesis)}
 let h=kaspa.postbody.reviewed_headers(r);let hpin=cp(b"KBPBHDR1");let records=kaspa.headercapture.observation_records(h);hpin.push_u64_le(records.len())
 for q in records{hpin.push(if q.incoming{1}else{0});hpin.push_u64_le(q.monotonic_ms);blob(mut hpin,q.bytes)}
 let hs=kaspa.headercapture.observation_headers(h);hpin.push_u64_le(hs.len())
 for w in hs{if !check_header(v,w){return .Err(.Binding)};cover(mut covered,w.hash,t.stamp.genesis);hpin.push_bytes(w.hash);hpin.push_bytes(sha(w.canonical))}
 let w=kaspa.headercapture.observation_window(h);hpin.push_u64_le(w[0]);hpin.push_u64_le(w[1]);let steps=kaspa.postbody.reviewed_steps(r);hpin.push_u64_le(steps.len());for x in steps{hpin.push(step_code(x))}
 let ss=kaspa.postbody.reviewed_snapshot(r);hpin.push_u64_le(kaspa.postbody.snapshot_observed_ms(ss));for n in kaspa.postbody.snapshot_counts(ss){count_optional(mut hpin,n)}
 let hh=sha(hpin);let ps=kaspa.postbody.reviewed_passes(r);if ps.len()!=2||ps[0].target!=s.sink||ps[1].target!=s.relay{return .Err(.Order)}
 let sink=pass_pin(v,ps[0],mut covered,t.stamp.genesis)?;let relay=pass_pin(v,ps[1],mut covered,t.stamp.genesis)?
 let orphans=kaspa.postbody.reviewed_orphans(r);let o=cp(b"KBPBORP1");o.push_u64_le(orphans.len());for x in orphans{cover(mut covered,x.hash,t.stamp.genesis);o.push_bytes(x.hash);o.push(if x.outcome==.Revalidated{1}else{2})}
 if t.ids.len()!=covered.len(){return .Err(.Binding)};for id in t.ids{if !covered.contains(id){return .Err(.Binding)}}
 let op=sha(o);let a=cp(b"KBPBTRN1");for x in [scope_pin(s),hh.clone(),sink.clone(),relay.clone(),op.clone()]{a.push_bytes(x)}
 let win=kaspa.postbody.reviewed_window(r);a.push_u64_le(win[0]);a.push_u64_le(win[1]);.Ok(Pins{header:move hh,sink:move sink,relay:move relay,orphans:move op,transcript:sha(a)})
}
// Diagnostic marker ledger only, using real prior WAL encoder. Four frames
// mean both reported passes, reported orphan result and terminal audit.
priv fn marker(t:Ticket,p:Pins,phase:u8,chain:[u8])->kaspa.persist.Row{
 let o=cp(b"KBPBGEN1");o.push(phase);for x in [t.stamp.pin.clone(),t.stamp.batch.clone(),t.stamp.requirements.clone(),scope_pin(t.scope),p.header.clone()]{o.push_bytes(x)};o.push_bytes(chain)
 kaspa.persist.Row{key:[28,1],value:move o}
}
priv fn plan(t:Ticket,p:Pins,r:kaspa.postbody.Review)->Result<Audit,Error>{
 let initial=sha(b"KBPBPRE1");let m=marker(t,p,0,initial);let .Ok(st)=kaspa.persist.initial([m.clone()]) else{return .Err(.Corrupt)}
 let base=kaspa.persist.encode(st);let wal=kaspa.journal.wal_header(st);let current=st.clone();let old=m.clone();let chain=initial.clone()
 let step=[p.sink.clone(),p.relay.clone(),p.orphans.clone(),p.transcript.clone()]
 for i in 0..4{
  let a=cp(b"KBPBCHN1");a.push_bytes(chain);a.push(i.to_u8()+1);a.push_bytes(step[i]);
  if i<3{a.push_bytes(t.acks[2*i]);a.push_bytes(t.acks[2*i+1])}else{a.push_bytes(t.stamp.pin)}
  chain=sha(a);let next=marker(t,p,(i+1).to_u8(),chain)
  let .Ok(f)=kaspa.journal.encode_frame(current,i,kaspa.persist.Batch{remove:[old.clone()],add:[next.clone()]}) else{return .Err(.Corrupt)}
  wal.push_bytes(f.frame);current=f.snapshot.clone();old=next.clone()
 }
 let image=kaspa.persist.encode(current);let .Ok(z)=kaspa.journal.replay(st,wal) else{return .Err(.Corrupt)}
 if z.incomplete_tail||z.frames!=4||z.valid_bytes!=wal.len()||kaspa.persist.encode(z.snapshot)!=image{return .Err(.Corrupt)}
 let sm=kaspa.postbody.summary(r)
 let out=Report{generation:t.scope.generation.clone(),catalog:t.stamp.catalog.clone(),lifecycle:t.scope.lifecycle.clone(),source:t.scope.source.clone(),stamp_pin:t.stamp.pin.clone(),batch_pin:t.stamp.batch.clone(),requirements_pin:t.stamp.requirements.clone(),transcript_pin:p.transcript.clone(),candidate_count:t.stamp.entries,missing_authenticated_bodies:t.stamp.entries,isolated_bodies:t.stamp.isolated,unresolved_references:t.stamp.refs,sink_reported:sm.sink_reported_missing,relay_reported:sm.relay_reported_missing,orphan_reported:sm.orphan_ok_reported+sm.orphan_failed_reported,image_pin:sha(image),wal_pin:sha(wal),checkpoint_pin:sha(base),stage_frames:4,structural_audit_complete:true,local_missing_index_authenticated:false,actual_orphan_validation_authenticated:false,current_history_authenticated:false,current_state_import_allowed:false,synced:false,state_written:false}
 .Ok(Audit{report:move out,base:move base,wal:move wal,image:move image})
}
pub fn complete(t:Ticket,v:kaspa.tn10_node_startup.View,r:kaspa.postbody.Review)->Result<Audit,Error>{
 if t.failed||t.acks.len()!=6{return .Err(.Incomplete)}
 let .Ok(s)=stamp(v,t.scope,t.ids) else{return .Err(.Stale)};if s.pin!=t.stamp.pin{return .Err(.Stale)}
 let p=content(v,t,r)?;plan(t,p,r)
}
// Cold verification rebinds exact current generation and full immutable
// diagnostic receipt. Recomputes bytes, not historical OS observations;
// no public issuer for current-state readiness or admission.
pub fn recover(v:kaspa.tn10_node_startup.View,s:kaspa.postbody.Scope,ids:[Vec<u8>],r:kaspa.postbody.Review,base:[u8],wal:[u8])->Result<Audit,Error>{
 if base.len()>4096||wal.len()>65536{return .Err(.Bounds)}
 let t=begin(v,s,ids)?;let p=content(v,t,r)?
 for _ in 0..6{t.acks.push(t.stamp.pin.clone())}
 let a=plan(t,p,r)?
 if a.base!=base{return .Err(.Corrupt)}
 if a.wal!=wal{if wal.len()<a.wal.len()&&a.wal[0..wal.len()]==wal{return .Err(.Incomplete)};return .Err(.Corrupt)}
 let .Ok(b)=kaspa.persist.decode(base) else{return .Err(.Corrupt)};let .Ok(z)=kaspa.journal.replay(b,wal) else{return .Err(.Corrupt)}
 if z.frames!=4||z.incomplete_tail||z.valid_bytes!=wal.len()||kaspa.persist.encode(z.snapshot)!=a.image{return .Err(.Corrupt)}
 .Ok(move a)
}
pub fn report(a:Audit)->Report{a.report.clone()}
pub fn base(a:Audit)->Vec<u8>{a.base.clone()}
pub fn wal(a:Audit)->Vec<u8>{a.wal.clone()}
pub fn image(a:Audit)->Vec<u8>{a.image.clone()}
pub fn authorize_current(_a:Audit)->Result<(),Error>{.Err(.CurrentAuthority)}
