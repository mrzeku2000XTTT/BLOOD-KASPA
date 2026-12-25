"""Actual public same-block records -> independent protoc relay fixtures.
Never network traffic synthesis or nonce search; no candidate generated
to pass PoW. Existing isolated official genesis capture is a wrong-type control.
"""
from pathlib import Path
import argparse,hashlib,json,gzip,copy,importlib.util,runpy,subprocess,shutil,sys
HERE=Path(__file__).resolve().parent;PORT=HERE.parent;ROOT=PORT.parent
SRC=PORT/'cli-replay/public-tn10-same-block/source.json'
VEC=PORT/'cli-replay/public-tn10-same-block/vectors.json'
BUNDLE=PORT/'tn10-header-bundle-context/public-header-bundle.json.gz'
PROOF=PORT/'tn10-header-bundle-context/source-receipt.json'
REFCAP=PORT/'peer-sync-checkpoint/fixtures/genesis-capture.json'
PROTO=ROOT/'protocol/p2p/proto'
src=json.loads(SRC.read_text());blocks=src['blocks']
bundle=json.loads(gzip.decompress(BUNDLE.read_bytes()));proof=json.loads(PROOF.read_text())
assert src['full_public_response_sha256']==bundle['original_batch_sha256']==proof['original_batch_sha256']
assert all({'id':b['verboseData']['hash'],'header':b['header']}==bundle['rows'][i] for i,b in enumerate(blocks))
# Prior independent existing public block/transaction oracle rechecks complete
# canonical same-block packaging, actual full transaction hashes / Merkle root.
prev=runpy.run_path(str(PORT/'cli-replay/smoke_same_block.py'),run_name='intake_public_reference')
v=prev['check']();assert v==json.loads(VEC.read_text())
spec=importlib.util.spec_from_file_location('codec',PORT/'peer-block-body-transport/verify_block.py')
codec=importlib.util.module_from_spec(spec);spec.loader.exec_module(codec)
spec=importlib.util.spec_from_file_location('pow_oracle',PORT/'tn10-header-bundle-context/pow_oracle.py')
pow_oracle=importlib.util.module_from_spec(spec);spec.loader.exec_module(pow_oracle)
PROT=shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13')
assert PROT
def le(x,n=8):return int(x).to_bytes(n,'little')
def pack(txt):
 return subprocess.check_output([PROT,'-I'+str(PROTO),'--encode=protowire.KaspadMessage','messages.proto'],input=txt.encode('ascii'))
def ht(h):
 q=codec.quote
 t=' '.join(f'{k}:{int(h[k])}' for k in ['version','timestamp','bits','nonce','daaScore','blueScore'])
 t+=' '+' '.join(f'{k} {{bytes:{q(bytes.fromhex(h[k]))}}}' for k in ['hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment','pruningPoint'])
 t+=' blueWork:'+q(int(h['blueWork'],16).to_bytes(24,'big').lstrip(b'\0'))
 runs=[]
 for i,l in enumerate(h['parents'],1):
  p=l['parentHashes']
  if runs and runs[-1][1]==p:runs[-1]=(i,p)
  else:runs.append((i,p))
 for i,p in runs:t+=' parents {cumulativeLevel:'+str(i)+' '+' '.join(f'parentHashes {{bytes:{q(bytes.fromhex(x))}}}' for x in p)+'}'
 return t
def txtext(row):
 t=[]
 for j,x in enumerate(blocks[row]['transactions']):
  mass=x.get('mass') or 0
  assert codec.pre(x,0,mass).hex()==v[row]['tx_preimages'][j]
  t.append('transactions {'+codec.transaction_text(x,mass)+'}')
 return ' '.join(t)
def reply(hrow,brow,route,field='block',req=0,header=None):
 h=ht(header or blocks[hrow]['header'])
 if field=='blockHeaders':text='blockHeaders {blockHeaders {'+h+'}}'
 else:text=field+' {header {'+h+'} '+txtext(brow)+'}'
 if route:text+=' response_id:'+str(route)
 if req:text+=' request_id:'+str(req)
 return pack(text)
def arr(v):return '['+','.join(map(str,v))+']'
def lit(b):return 'b"'+b.hex()+'"'
def pin(indices):
 o=b'KBTN1001'+le(len(indices))
 for i in indices:
  raw=bytes.fromhex(v[i]['header_hex']);id=bytes.fromhex(v[i]['hash'])
  o+=id+le(len(raw))+raw
 return hashlib.sha256(o).digest()
def inp(i):
 return f'in_row({lit(bytes.fromhex(v[i]["hash"]))},{lit(bytes.fromhex(v[i]["header_hex"]))})'
def pool(indices):
 return '['+','.join(inp(i) for i in indices)+']'
def pf(i):
 return proof['fixtures']['actual_full']['proofs'][i]
# actual original multi-row/candidate pool. Scenario replay clock same across
# current and expanded source; exact source comes from prior public capture.
clock=max(int(x['header']['timestamp']) for x in blocks)
# Actual body/root-link responses reconstructed protobuf, not peer capture.
assert v[7]['root']!=v[8]['root']
wires={
 'good7':reply(7,7,400),
 'good6_next':reply(6,6,401),
 'wrong6':reply(6,6,400),
 'wrong_route7':reply(7,7,799),
 'wrong_request7':reply(7,7,400,req=7),
 'unsolicited7':reply(7,7,0),
 'bad_root7':reply(7,8,400),
 'header_only7':reply(7,7,400,field='blockHeaders'),
 'multi0':reply(0,0,600),
 'multi1':reply(1,1,600)
}
capture=json.loads(REFCAP.read_text())
assert capture['source'].startswith('Actual isolated local official Rusty Kaspa v2.3.0')
wire_genesis=next(x for x in capture['frames'] if x['field']==13)
wires['real_isolated_genesis_other_type']=bytes.fromhex(wire_genesis['wire_hex'])
assert hashlib.sha256(wires['real_isolated_genesis_other_type']).hexdigest()==wire_genesis['sha256']
# Test-only synthetic outstanding exact ID: fixed timestamp+1, same nonce,
# unchanged original actual body root/transactions. No mining/nonce search.
h=copy.deepcopy(blocks[7]['header']);h['timestamp']=str(int(h['timestamp'])+1)
mut_pre=prev['header'](h);mut_id=hashlib.blake2b(mut_pre,key=b'BlockHash',digest_size=32).digest()
pre=bytes.fromhex(pf(7)['pre']);pw,_=pow_oracle.pow_value(pre,int(h['timestamp']),int(h['nonce']))
bits=h['bits'];e=bits>>24;m=bits&0xffffff;t=m>>(8*(3-e)) if e<=3 else (m<<(8*(e-3)))%(1<<256)
assert int.from_bytes(pw,'little')>t
wires['invalid_pow7']=reply(7,7,400,header=h)
COMMON='''namespace kaspa.tn10_relay_intake
fn unhex(s:[u8])->Vec<u8>{
    let v:Vec<u8>=[]
    for j in 0..s.len()/2{
        let a=s[2*j];let b=s[2*j+1]
        v.push(((if a<=57{a-48}else{a-87})<<4)|(if b<=57{b-48}else{b-87}))
    }
    v
}
fn in_row(id:[u8],raw:[u8])->kaspa.tn10_bundle.Input{kaspa.tn10_bundle.Input{id:unhex(id),preimage:unhex(raw)}}
'''
def wirefn(k):return f'fn {k}()->Vec<u8>{{unhex({lit(wires[k])})}}\n'
def source_fn(name,indices):return f'fn {name}()->Vec<kaspa.tn10_bundle.Input>{{{pool(indices)}}}\n'
def receipt_assert(i,wname,var,route):
 r=pf(i);b=v[i]
 return f'''    assert {var}.request_id=={route} && {var}.id=={arr(bytes.fromhex(b['hash']))}
    assert {var}.canonical_header==unhex({lit(bytes.fromhex(b['header_hex']))})
    assert {var}.body_merkle_root=={arr(bytes.fromhex(b['root']))} && {var}.transaction_count=={b['transaction_count']}
    assert {var}.response_sha256=={arr(hashlib.sha256(wires[wname]).digest())}
    assert {var}.pre_pow=={arr(bytes.fromhex(r['pre']))} && {var}.pow_le=={arr(bytes.fromhex(r['pow']))} && {var}.block_level=={r['level']}
    assert {var}.passes_declared_target && {var}.body_root_matched && !{var}.historical_context_authenticated
    assert !{var}.revealed_in_scheduler && !{var}.live_admission_allowed
'''
vm=COMMON+source_fn('child8',[8])+source_fn('pair78',[7,8])+''.join(wirefn(k) for k in ['good7','wrong6','wrong_route7','wrong_request7','unsolicited7','bad_root7','header_only7','real_isolated_genesis_other_type','invalid_pow7'])
vm+=f'''fn start8()->Option<Session>{{
    let f=child8();let .Ok(b)=kaspa.tn10_bundle.open_bundle(f,{arr(pin([8]))},{clock}) else{{return .None}}
    let .Ok(s)=start(b,f,[0u64],1,400) else{{return .None}}
    .Some(move s)
}}
test "actual requested relay response body root and real fixed PoW stage but never reveal"{{
    let .Some(s)=start8() else{{assert false;return}}
    assert outstanding(s).len()==1 && outstanding(s)[0].id=={arr(bytes.fromhex(v[7]['hash']))}
    assert outstanding(s)[0].request_id==400 && outstanding(s)[0].state==.Awaiting
    let before=kaspa.tn10_frontier.plan_pin(plan(s))
    let .Ok(r)=receive(mut s,good7()) else{{assert false;return}}
{receipt_assert(7,'good7','r',400)}    assert outstanding(s)[0].state==.Staged && staged(s).len()==1
    assert kaspa.tn10_frontier.plan_pin(plan(s))==before
    assert kaspa.tn10_frontier.summary(plan(s)).direct_ready_count==0 && kaspa.tn10_frontier.summary(plan(s)).live_admission_count==0
    assert receive(mut s,good7()) is .Err(.RouteClosed)
}}
test "wrong route, response kind, identity, root and malformed envelopes reject without clearing outstanding"{{
    let .Some(s)=start8() else{{assert false;return}}
    assert receive(mut s,[255u8]) is .Err(.MalformedEnvelope)
    assert receive(mut s,wrong_route7()) is .Err(.WrongRoute)
    assert receive(mut s,wrong_request7()) is .Err(.WrongRoute)
    assert receive(mut s,unsolicited7()) is .Err(.WrongRoute)
    assert receive(mut s,header_only7()) is .Err(.WrongResponseType)
    assert receive(mut s,real_isolated_genesis_other_type()) is .Err(.WrongResponseType)
    assert receive(mut s,wrong6()) is .Err(.WrongIdentity)
    assert receive(mut s,bad_root7()) is .Err(.MalformedBlockOrRoot)
    assert staged(s).len()==0 && outstanding(s)[0].state==.Awaiting
}}
test "test-only exact outstanding invalid fixed nonce rejects proof before staging"{{
    let .Some(s)=start8() else{{assert false;return}}
    // Test-only private pending substitution exercises proof gate for an
    // exact expected hash. This mutated header is NOT in any actual plan
    // or verified source, cannot be requested through public Session API.
    s.pending[0].id={arr(mut_id)}
    assert receive(mut s,invalid_pow7()) is .Err(.InvalidProof)
    assert staged(s).len()==0 && outstanding(s)[0].state==.Awaiting
}}
'''
native='namespace kaspa.tn10_relay_intake\n'+source_fn('child2',[2])+source_fn('triple012',[0,1,2])+''.join(wirefn(k) for k in ['good6_next','multi0','multi1'])
native+=f'''test "actual independent pair expansion reveals only staged header, renews route and preserves history waits"{{
    let .Some(s)=start8() else{{assert false;return}}
    let .Ok(r)=receive(mut s,good7()) else{{assert false;return}}
    let f=pair78();let pin:Vec<u8>={arr(pin([7,8]))}
    let .Ok(b)=kaspa.tn10_bundle.open_bundle(f,pin,{clock}) else{{assert false;return}}
    assert apply_expansion(mut s,b,f,[],401) is .Err(.MissingExpansionPin)
    assert apply_expansion(mut s,b,f,pin,400) is .Err(.RouteReuse)
    assert apply_expansion(mut s,b,child8(),pin,401) is .Err(.ExpansionSourceMismatch)
    assert apply_expansion(mut s,b,f,Vec.filled(32,7u8),401) is .Err(.ExpansionPinMismatch)
    let bad=f.clone();bad[0].preimage[0]=255
    assert apply_expansion(mut s,b,bad,pin,401) is .Err(.ExpansionPinMismatch)
    assert staged(s).len()==1 && outstanding(s)[0].state==.Staged
    let .Ok(x)=apply_expansion(mut s,b,f,pin,401) else{{assert false;return}}
    assert x.prior_pin=={arr(pin([8]))} && x.expanded_pin==pin
    assert x.retained_old_rows==1 && x.new_rows==2 && x.retired_outstanding==1
    assert x.revealed==[f[0].id.clone()] && x.staged_receipts.len()==1
    assert x.staged_receipts[0].revealed_in_scheduler && !x.staged_receipts[0].live_admission_allowed
    assert !x.historical_context_authenticated && !x.live_admission_allowed && staged(s).len()==0
    assert kaspa.tn10_frontier.summary(x.renewed_plan).direct_ready_count==1
    assert kaspa.tn10_frontier.summary(x.renewed_plan).ancestry_ready_count==0
    assert kaspa.tn10_frontier.summary(x.renewed_plan).live_admission_count==0
    assert outstanding(s).len()==1 && outstanding(s)[0].request_id==401
    assert outstanding(s)[0].id=={arr(bytes.fromhex(v[6]['hash']))} && route_high_water(s)==401
    assert receive(mut s,good7()) is .Err(.WrongRoute)
    assert apply_expansion(mut s,b,f,pin,402) is .Err(.NoStaged)
    let .Ok(n)=receive(mut s,good6_next()) else{{assert false;return}}
{receipt_assert(6,'good6_next','n',401)}    assert kaspa.tn10_frontier.plan_pin(plan(s))==pin && staged(s).len()==1
}}
test "actual multi-hash relay route ordered bodies and exact two-header expansion"{{
    let child=child2();let .Ok(b)=kaspa.tn10_bundle.open_bundle(child,{arr(pin([2]))},{clock}) else{{assert false;return}}
    let .Ok(s)=start(b,child,[0u64],2,600) else{{assert false;return}}
    let p=outstanding(s)
    assert p.len()==2 && p[0].request_id==600 && p[1].request_id==600
    assert p[0].id=={arr(bytes.fromhex(v[1]['hash']))} && p[1].id=={arr(bytes.fromhex(v[0]['hash']))}
    assert receive(mut s,multi0()) is .Err(.OutOfOrder)
    let .Ok(r1)=receive(mut s,multi1()) else{{assert false;return}}
{receipt_assert(1,'multi1','r1',600)}    assert receive(mut s,multi1()) is .Err(.WrongIdentity)
    let .Ok(r0)=receive(mut s,multi0()) else{{assert false;return}}
{receipt_assert(0,'multi0','r0',600)}    assert staged(s).len()==2 && receive(mut s,multi0()) is .Err(.RouteClosed)
    let f=triple012();let pin:Vec<u8>={arr(pin([0,1,2]))}
    let .Ok(b)=kaspa.tn10_bundle.open_bundle(f,pin,{clock}) else{{assert false;return}}
    let .Ok(x)=apply_expansion(mut s,b,f,pin,601) else{{assert false;return}}
    assert x.revealed==[f[1].id.clone(),f[0].id.clone()] && x.new_rows==3 && x.retained_old_rows==1
    assert kaspa.tn10_frontier.summary(x.renewed_plan).external_direct_count==4
    assert kaspa.tn10_frontier.summary(x.renewed_plan).direct_ready_count==1
    assert kaspa.tn10_frontier.summary(x.renewed_plan).ancestry_ready_count==0
    assert kaspa.tn10_frontier.summary(x.renewed_plan).ibd_body_ready_count==0
    assert outstanding(s).len()==4 && route_high_water(s)==602 && !x.live_admission_allowed
    assert receive(mut s,multi1()) is .Err(.WrongRoute)
}}
'''
sources=['tn10-header-bundle-context/bundle.blood','tn10-frontier-scheduler/scheduler.blood',
 'tn10-window-history-bootstrap/history.blood','peer-block-body-transport/body/wire.blood','peer-message-stream/stream/envelope.blood',
 'peer-header-transport/transport/wire.blood','peer-sync-messages/payload.blood','peer-block-body-transport/verify_block.py','cli-replay/smoke_same_block.py']
receipt=dict(pin=proof['pin'],original_batch_sha256=src['full_public_response_sha256'],source_body_projection_sha256=hashlib.sha256(SRC.read_bytes()).hexdigest(),
 canonical_body_oracle_sha256=hashlib.sha256(VEC.read_bytes()).hexdigest(),bundle_projection_sha256=hashlib.sha256(BUNDLE.read_bytes()).hexdigest(),
 proof_receipt_sha256=hashlib.sha256(PROOF.read_bytes()).hexdigest(),isolated_reference_genesis_capture_sha256=hashlib.sha256(REFCAP.read_bytes()).hexdigest(),
 source_url=src['source_url'],wire_scope='protoc reconstructed real historical public data, not captured relay traffic; one prior actual isolated genesis wrong-type response only',
 sources={p:hashlib.sha256((PORT/p).read_bytes()).hexdigest() for p in sources},
 rust_sources={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in ['protocol/p2p/proto/messages.proto','protocol/p2p/proto/p2p.proto','protocol/flows/src/v10/blockrelay/handle_requests.rs','protocol/flows/src/v10/blockrelay/flow.rs']},
 wire={k:dict(bytes=len(w),sha256=hashlib.sha256(w).hexdigest()) for k,w in wires.items()},
 actual_rows={str(i):dict(id=v[i]['hash'],root=v[i]['root'],transactions=v[i]['transaction_count'],proof=pf(i)) for i in [0,1,2,6,7,8]},
 source_pins={','.join(map(str,ids)):pin(ids).hex() for ids in [[8],[7,8],[2],[0,1,2]]},
 invalid_pow_test=dict(scope='private test-only synthetic expected hash, no live/request source',id=mut_id.hex(),pow_le=pw.hex(),nonce=h['nonce'],timestamp=h['timestamp']))
out={'oracle_tests.blood':vm,'native_full_tests.blood':native,'source-receipt.json':json.dumps(receipt,sort_keys=True,indent=2)+'\n'}
a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');opt=a.parse_args()
for f,s in out.items():
 if opt.check:assert (HERE/f).read_text()==s,f
 else:(HERE/f).write_text(s)
print('actual wire sizes',[(k,len(w)) for k,w in wires.items()])
print('actual source pins',receipt['source_pins'])
