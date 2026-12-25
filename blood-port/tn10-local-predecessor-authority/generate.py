"""Canonical local reference/ancestor oracle. Reuse prior actual routed evidence fixtures."""
from pathlib import Path
import argparse,hashlib,json,gzip
HERE=Path(__file__).resolve().parent;PORT=HERE.parent;ROOT=PORT.parent
C=PORT/'node-p2p-rpc-checkpoint-loopback/VERIFICATION.json';CF=PORT/'node-p2p-rpc-checkpoint-loopback/FIXTURES.json'
P=PORT/'tn10-header-bundle-context/public-header-bundle.json.gz';PROOF=PORT/'tn10-header-bundle-context/source-receipt.json'
A=PORT/'tn10-window-acquisition/source-receipt.json';AR=PORT/'tn10-window-acquisition/oracle_tests.blood';AN=PORT/'tn10-window-acquisition/native_fixture_tests.blood'
old=json.loads(C.read_text());case=old['cases'][0]
assert case['protocol']==11 and case['mode']=='valid' and case['combined_rc']==0 and case['shared_checkpoint_in_memory']
assert case['reference_shutdown_rc']==0 and all(case['reference_log_evidence'].values())
assert old['isolation']['interfaces']==['lo'] and old['isolation']['isolation_reverified_after_children']
frames={(r['field'],r['route']):bytes.fromhex(r['wire_hex']) for r in case['actual_capture']}
assert list(frames)==[(54,0),(43,0),(13,23),(57,24)]
for x in json.loads(CF.read_text())['expected_frames']:
 raw=frames[x['field'],x['route']];assert raw.hex()==x['wire_hex'] and hashlib.sha256(raw).hexdigest()==x['sha256']
def le(x,n=8):return int(x).to_bytes(n,'little')
def sha(x):return hashlib.sha256(x).digest()
def arr(v):return '['+','.join(map(str,v))+']'
def lit(b):return 'b"'+b.hex()+'"'
cap_pin=sha(b'KBLSTA01'+b''.join(le(len(v))+v for v in frames.values()))
g=json.loads((PORT/'genesis-bootstrap/source-receipt.json').read_text())['fixtures']['Testnet10']
gen=bytes.fromhex(g['genesis_hash']);root=bytes.fromhex(g['header_utxo_commitment'])
assert hashlib.blake2b(bytes.fromhex(g['header_preimage']),key=b'BlockHash',digest_size=32).digest()==gen
genpin=bytes.fromhex('f9d5a8fc97ba41b4f6c7b9bcc6e8bb179c89a5910f95e686ac59edafab12402e')
assert genpin.hex() in (PORT/'pruning-proof-authentication/README.md').read_text()
projection=json.loads(gzip.decompress(P.read_bytes()));raw=projection['rows'];proof=json.loads(PROOF.read_text())
assert proof['projection_sha256']==sha(P.read_bytes()).hex()
acq=json.loads(A.read_text());assert acq['source_projection_sha256']==sha(P.read_bytes()).hex()
def pre(h):
 b=le(h['version'],2)+le(len(h['parents']))
 for l in h['parents']:b+=le(len(l['parentHashes']))+b''.join(bytes.fromhex(p) for p in l['parentHashes'])
 b+=b''.join(bytes.fromhex(h[k]) for k in ['hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'])
 b+=le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])
 w=int(h['blueWork'],16).to_bytes(24,'big').lstrip(b'\0')
 return b+le(len(w))+w+bytes.fromhex(h['pruningPoint'])
def bundle_pin(rows):
 b=b'KBTN1001'+le(len(rows))
 for r in rows:
  p=pre(r['header']);i=bytes.fromhex(r['id']);assert hashlib.blake2b(p,key=b'BlockHash',digest_size=32).digest()==i
  b+=i+le(len(p))+p
 return sha(b)
assert bundle_pin(raw).hex()==proof['fixtures']['actual_full']['pin']
# Independent set-based direct ancestry and exact unresolved genesis frontier.
def index_oracle(rows):
 ids=[bytes.fromhex(r['id']) for r in rows];known=set(ids)
 docs=[[bytes.fromhex(i) for i in r['header']['parents'][0]['parentHashes']] for r in rows]
 external=sorted({x for p in docs for x in p if x not in known and x!=gen})
 past={x:{x} for x in external+[gen]};rooted={gen};rr=[];digest=b''
 for i,(id,p) in enumerate(zip(ids,docs)):
  past[id]={id}.union(*(past[x] for x in p))
  if set(p)<=rooted:rooted.add(id)
  frontier=sorted(past[id]&set(external));known_anc=len((past[id]&known)-{id})
  r=dict(row=i,id=id.hex(),parents=[x.hex() for x in p],known_ancestors=known_anc,frontier=[x.hex() for x in frontier],
         observed_genesis=gen in past[id],rooted=id in rooted)
  rr.append(r)
  digest+=sha(le(i)+id+le(len(p))+b''.join(p)+le(known_anc)+le(len(frontier))+b''.join(frontier)+bytes([r['observed_genesis'],r['rooted']]))
 pairs=sha(b''.join(bytes(x in past[y] for x in ids) for y in ids))
 prefix=0
 for x in ids:
  if x not in rooted:break
  prefix+=1
 return dict(rows=len(rows),pin=bundle_pin(rows).hex(),rooted=len(rooted)-1,prefix=prefix,observed_genesis=sum(r['observed_genesis'] for r in rr),
             frontier=[x.hex() for x in external],row_digest=sha(digest).hex(),pair_digest=pairs.hex(),reports=rr)
full=index_oracle(raw);one=index_oracle([raw[8]]);pair=index_oracle(raw[7:9]);triple=index_oracle(raw[6:9])
print('full actual rows',full['rows'],'rooted',full['rooted'],'known path',full['observed_genesis'],'external',len(full['frontier']),'last known ancestors',full['reports'][-1]['known_ancestors'])
print('new pair/triple frontier',pair['frontier'],triple['frontier'])
COMMON='''namespace kaspa.tn10_local_authority
fn unhex(s:[u8])->Vec<u8>{let v:Vec<u8>=[];for j in 0..s.len()/2{
    let a=s[2*j];let b=s[2*j+1]
    v.push(((if a<=57{a-48}else{a-87})<<4)|(if b<=57{b-48}else{b-87}))
};v}
fn in_row(id:[u8],raw:[u8])->kaspa.tn10_bundle.Input{kaspa.tn10_bundle.Input{id:unhex(id),preimage:unhex(raw)}}
fn index_digest(x:AncestorIndex)->Vec<u8>{
    let out:Vec<u8>=[]
    for i in 0..x.rows.len(){
        let .Some(r)=indexed_row(x,i) else{return []}
        let v:Vec<u8>=[]
        append64(mut v,r.row);for a in r.id{v.push(a)}
        append64(mut v,r.direct_ids.len());for a in r.direct_ids{for b in a{v.push(b)}}
        append64(mut v,r.known_ancestor_rows)
        append64(mut v,r.unresolved_external_frontier.len());for a in r.unresolved_external_frontier{for b in a{v.push(b)}}
        v.push(if r.observed_genesis_path{1u8}else{0u8});v.push(if r.complete_direct_graph_from_genesis{1u8}else{0u8})
        for q in std.crypto.sha256(v){out.push(q)}
    }
    digest(out)
}
fn pair_digest(x:AncestorIndex)->Vec<u8>{
    let out:Vec<u8>=[]
    for j in 0..x.rows.len(){for i in 0..x.rows.len(){out.push(if has(x.past,x.words,i,j){1u8}else{0u8})}}
    digest(out)
}
'''
def fixture_fn(name,rows):
 return f'fn {name}()->Vec<kaspa.tn10_bundle.Input>{{\n    let f:Vec<kaspa.tn10_bundle.Input>=[]\n'+''.join(f'    f.push(in_row({lit(bytes.fromhex(r["id"]))},{lit(pre(r["header"]))}))\n' for r in rows)+'    f\n}\n'
def extract_fn(path,name):
 # Prior generator emits each exact independent fixture helper as one line.
 matches=[x for x in path.read_text().splitlines() if x.startswith('fn '+name+'(')]
 assert len(matches)==1,(path,name)
 return matches[0]+'\n'
cap='fn actual_capture()->kaspa.checkpoint.Capture{kaspa.checkpoint.Capture{'+','.join(f'{k}:unhex({lit(frames[t])})' for k,t in [('locator',(54,0)),('done',(43,0)),('block',(13,23)),('body',(57,24))])+'}}\n'
vm=COMMON+cap+''.join(extract_fn(AR,n) for n in ['initial8_source','initial8_rows'])
vm+=f'''fn local()->Option<LocalAuthority>{{
    let .Ok(a)=open_local(actual_capture(),{arr(cap_pin)}) else{{return .None}}
    .Some(move a)
}}
test "actual isolated reference genesis uniquely authenticates local body status and pristine state"{{
    let .Some(a)=local() else{{assert false;return}}
    let s=local_summary(a)
    assert s.genesis_id=={arr(gen)} && s.empty_utxo_root=={arr(root)}
    assert s.capture_pin=={arr(cap_pin)} && s.known_status_rows==1 && s.local_genesis_body_known
    assert !s.current_history_authenticated && !s.proof_adoption_allowed && !s.genesis_pruning_comparison_verified
    assert local_status(a,s.genesis_id) is .AuthenticatedLocalGenesisBody
    assert local_status(a,initial8_rows()[0].id) is .MissingAuthenticatedStatus
    let bad=actual_capture();bad.body[bad.body.len()-1]=bad.body[bad.body.len()-1]^1
    assert open_local(bad,{arr(cap_pin)}) is .Err(.CapturePin)
    let .Some(p)=capture_pin(bad) else{{assert false;return}}
    assert open_local(bad,p) is .Err(.GenesisCapture)
}}
test "one actual current header cannot bridge unknown frontier to known sealed genesis"{{
    let .Some(a)=local() else{{assert false;return}}
    let input=initial8_rows();let pin=initial8_source()
    let .Ok(b)=kaspa.tn10_bundle.open_bundle(input,pin,1798150300000) else{{assert false;return}}
    let .Ok(x)=prepare_index(a,b,input,pin) else{{assert false;return}}
    let s=index_summary(x)
    assert s.row_count==1 && s.genesis_rooted_rows==0 && s.rooted_prefix_rows==0 && s.observed_genesis_path_count==0
    assert index_digest(x)=={arr(bytes.fromhex(one['row_digest']))}
    assert pair_digest(x)=={arr(bytes.fromhex(one['pair_digest']))}
    let g=local_summary(a).genesis_id
    assert observed_ancestor(x,g,g)==.Some(true)
    assert observed_ancestor(x,g,input[0].id)==.Some(false)
    let .Some(r)=indexed_row(x,0) else{{assert false;return}}
    assert r.unresolved_external_frontier==[{arr(bytes.fromhex(one['frontier'][0]))}]
    assert local_status(a,r.direct_ids[0]) is .MissingAuthenticatedStatus
    let bad=input.clone();bad[0].preimage[0]=255
    assert prepare_index(a,b,bad,pin) is .Err(.SourcePin)
}}
'''
native_comp='namespace kaspa.tn10_local_authority\n'+''.join(extract_fn(AR,n) for n in ['initial8_checkpoint_pin','good7'])+''.join(extract_fn(AN,n) for n in [
 'expanded78_source','expanded78_checkpoint_pin','expanded78_rows','expanded78_wire','expanded78_pin','expanded678_source','expanded678_checkpoint_pin','expanded678_rows','old_route6','new_route6'])
native_comp+=f'''test "actual sealed genesis proof status composed across two genuine relay expansions and numeric checkpoint restart"{{
    let .Some(local)=local() else{{assert false;return}}
    let input=initial8_rows();let source=initial8_source();let target=input[0].id.clone()
    let .Ok(b)=kaspa.tn10_bundle.open_bundle(input,source,1798150300000) else{{assert false;return}}
    let .Ok(acq)=kaspa.tn10_window_acquisition.start(b,input,source,target,1,400) else{{assert false;return}}
    assert assess(local,b,input,acq,source,initial8_checkpoint_pin(),target) is .Err(.MissingGenesisProof)
    assert attest_genesis_pruning(mut local,Vec.filled(32,3u8)) is .Err(.GenesisProofPin)
    assert attest_genesis_pruning(mut local,{arr(genpin)}) is .Ok(_)
    let l=local_summary(local)
    assert l.genesis_pruning_comparison_verified && l.genesis_proof_pin=={arr(genpin)} && !l.proof_adoption_allowed
    let .Ok(before)=assess(local,b,input,acq,source,initial8_checkpoint_pin(),target) else{{assert false;return}}
    assert !before.plan_immediate_direct_visible && before.parents.len()==1 && before.selected_parent.is_none()
    assert before.prior_status_missing_headers==before.plan_missing_direct && before.prior_status_missing_bodies==before.plan_missing_direct
    assert before.target_local_status is .MissingAuthenticatedStatus
    assert before.numeric_import_refused && before.pruning_current_import_refused && !before.live_admission_allowed
    let .Ok(received)=kaspa.tn10_window_acquisition.receive(mut acq,good7()) else{{assert false;return}}
    assert assess(local,b,input,acq,source,initial8_checkpoint_pin(),target) is .Err(.WindowHandoff)
    let pair=expanded78_rows();let pin=expanded78_source()
    let .Ok(bp)=kaspa.tn10_bundle.open_bundle(pair,pin,1798150300000) else{{assert false;return}}
    let .Ok(t)=kaspa.tn10_window_acquisition.extend(mut acq,bp,pair,pin,401) else{{assert false;return}}
    assert t.revealed==[pair[0].id.clone()] && received.id==pair[0].id
    let .Ok(after)=assess(local,bp,pair,acq,pin,expanded78_checkpoint_pin(),target) else{{assert false;return}}
    assert after.plan_immediate_direct_visible && after.plan_missing_direct.len()==0
    assert after.parents.len()==1 && after.parents[0].visible_in_current_plan && after.parents[0].status is .MissingAuthenticatedStatus
    assert after.selected_parent==.Some(pair[0].id.clone()) && after.selected_local_status is .MissingAuthenticatedStatus
    assert after.prior_status_missing_headers==[pair[0].id.clone()] && after.prior_status_missing_bodies==[pair[0].id.clone()]
    assert after.index.known_ancestor_rows==1 && !after.index.complete_direct_graph_from_genesis && !after.index.observed_genesis_path
    assert after.index.unresolved_external_frontier==[{arr(bytes.fromhex(pair['frontier'][0]))}]
    assert after.numeric_import_refused && after.pruning_current_import_refused && after.handoff.needs_predecessor_status
    assert after.bridge.needs_authenticated_selected_parent_ancestry && after.bridge.needs_complete_current_daa_cache &&
        after.bridge.needs_complete_current_pmt_cache && after.bridge.needs_adopted_processing_pruning
    assert !after.current_predecessor_status_authenticated && !after.current_processing_pruning_authenticated &&
        !after.current_daa_authenticated && !after.current_median_authenticated && !after.ibd_body_fetch_allowed && !after.live_admission_allowed
    assert !after.declared_pruning_is_local_genesis && after.declared_pruning_local_status is .MissingAuthenticatedStatus
    assert after.continuation_requests[0].id=={arr(bytes.fromhex(pair['frontier'][0]))}
    // Reopen actual independently pinned acquisition bytes, not a caller
    // invented status/receipt. Actual previously bound partial checkpoint.
    let .Ok(saved)=kaspa.tn10_window_acquisition.save(acq) else{{assert false;return}}
    assert saved.wire==expanded78_wire() && saved.pin==expanded78_pin()
    let .Ok(restarted)=kaspa.tn10_window_acquisition.resume(expanded78_wire(),expanded78_pin(),bp,pair,pin,402) else{{assert false;return}}
    let .Ok(reopened)=assess(local,bp,pair,restarted,pin,expanded78_checkpoint_pin(),target) else{{assert false;return}}
    assert reopened.prior_status_missing_headers==after.prior_status_missing_headers && reopened.continuation_requests[0].id==after.continuation_requests[0].id
    assert kaspa.tn10_window_acquisition.receive(mut restarted,old_route6()) is .Err(.Relay(.WrongRoute))
    let .Ok(second)=kaspa.tn10_window_acquisition.receive(mut restarted,new_route6()) else{{assert false;return}}
    let triple=expanded678_rows();let tp=expanded678_source()
    let .Ok(bt)=kaspa.tn10_bundle.open_bundle(triple,tp,1798150300000) else{{assert false;return}}
    let .Ok(t2)=kaspa.tn10_window_acquisition.extend(mut restarted,bt,triple,tp,403) else{{assert false;return}}
    assert t2.revealed==[triple[0].id.clone()] && second.id==triple[0].id
    let .Ok(end)=assess(local,bt,triple,restarted,tp,expanded678_checkpoint_pin(),target) else{{assert false;return}}
    assert end.index.known_ancestor_rows==2 && !end.index.observed_genesis_path && !end.index.complete_direct_graph_from_genesis
    assert end.index.unresolved_external_frontier==[{','.join(arr(bytes.fromhex(x)) for x in triple['frontier'])}]
    assert end.prior_status_missing_headers==[triple[1].id.clone()] && end.prior_status_missing_bodies==[triple[1].id.clone()]
    assert end.parents[0].visible_in_current_plan && end.parents[0].status is .MissingAuthenticatedStatus
    assert end.handoff.needs_predecessor_status && end.numeric_import_refused && end.pruning_current_import_refused
    assert end.continuation_requests[0].id=={arr(bytes.fromhex(triple['frontier'][0]))}
    assert end.continuation_requests[1].id=={arr(bytes.fromhex(triple['frontier'][1]))}
    assert local_status(local,triple[0].id) is .MissingAuthenticatedStatus &&
        local_status(local,triple[1].id) is .MissingAuthenticatedStatus && local_status(local,target) is .MissingAuthenticatedStatus
    assert local_status(local,l.genesis_id) is .AuthenticatedLocalGenesisBody && local_summary(local).known_status_rows==1
    assert !end.live_admission_allowed && !end.ibd_body_fetch_allowed
    assert assess(local,bt,triple,restarted,tp,Vec.filled(32,7u8),target) is .Err(.WindowHandoff)
}}
'''
native_full='namespace kaspa.tn10_local_authority\n'+fixture_fn('actual_full',raw)+f'''test "native actual251 canonical observed ancestry and unresolved genesis frontier index"{{
    let .Some(a)=local() else{{assert false;return}}
    let f=actual_full();let pin:Vec<u8>={arr(bundle_pin(raw))}
    let .Ok(b)=kaspa.tn10_bundle.open_bundle(f,pin,1798150300000) else{{assert false;return}}
    let .Ok(x)=prepare_index(a,b,f,pin) else{{assert false;return}}
    let s=index_summary(x)
    assert s.row_count==251 && s.genesis_rooted_rows==0 && s.rooted_prefix_rows==0 && s.observed_genesis_path_count==0
    assert s.unique_missing_direct==[{','.join(arr(bytes.fromhex(x)) for x in full['frontier'])}]
    assert index_digest(x)=={arr(bytes.fromhex(full['row_digest']))}
    assert pair_digest(x)=={arr(bytes.fromhex(full['pair_digest']))}
    let .Some(last)=indexed_row(x,250) else{{assert false;return}}
    assert last.known_ancestor_rows=={full['reports'][-1]['known_ancestors']} && !last.complete_direct_graph_from_genesis
    assert local_status(a,last.id) is .MissingAuthenticatedStatus && local_summary(a).known_status_rows==1
}}
'''
sources=['peer-sync-checkpoint/session/session.blood','genesis-bootstrap/bootstrap.blood','block-admission-queue/queue.blood',
         'pruning-proof-authentication/auth.blood','pruning-proof-authentication/derive.blood','pruning-proof-authentication/compare.blood',
         'tn10-header-bundle-context/bundle.blood','tn10-frontier-scheduler/scheduler.blood','tn10-frontier-relay-intake/intake.blood',
         'tn10-window-history-bootstrap/history.blood','tn10-window-checkpoint/checkpoint.blood','tn10-numeric-window-service/handoff.blood',
         'tn10-window-acquisition/acquisition.blood']
receipt=dict(sources={f:sha((PORT/f).read_bytes()).hex() for f in sources},scope='Exact actual local genesis status only, full current source ancestry shape and relay/window evidence remain blocked',
            pin=proof['pin'],capture_sha256=sha(C.read_bytes()).hex(),capture_pin=cap_pin.hex(),
            genesis=gen.hex(),empty_utxo_root=root.hex(),genesis_proof_pin=genpin.hex(),
            previous_acquisition_receipt_sha256=sha(A.read_bytes()).hex(),previous_acquisition_fixtures_sha256=[sha(AR.read_bytes()).hex(),sha(AN.read_bytes()).hex()],
            source_projection_sha256=sha(P.read_bytes()).hex(),source_proof_receipt_sha256=sha(PROOF.read_bytes()).hex(),
            indexed=dict(actual_full=full,one=one,pair=pair,triple=triple),
            transitions={k:acq['fixtures'][k] for k in ['initial8','expanded78','expanded678']})
outs={'oracle_tests.blood':vm,'native_composition_tests.blood':native_comp,'native_full_tests.blood':native_full,
      'source-receipt.json':json.dumps(receipt,separators=(',',':'),sort_keys=True)+'\n'}
pa=argparse.ArgumentParser();pa.add_argument('--check',action='store_true');opt=pa.parse_args()
for f,s in outs.items():
 if opt.check:assert (HERE/f).read_text()==s,f
 else:(HERE/f).write_text(s)
print('capture pin',cap_pin.hex(),'full index',full['row_digest'],'pairs',full['pair_digest'])
