#!/usr/bin/env python3
"""Actual archive accepted-past member + current TN10 unavailable proof gates."""
from pathlib import Path
import json,gzip,runpy,hashlib,sys,struct
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;P=HERE.parent
old=runpy.run_path(str(P/'historical-transaction-acceptance/generate_vectors.py'),run_name='archive_oracle')
tn=runpy.run_path(str(P/'tn10-transaction-evidence/generate_vectors.py'),run_name='current_public_oracle')
arr=old['arr'];hx=old['hx'];he=bytes.fromhex;rb=old['rb'];direct_code=old['direct_code']
ARCHIVE_RECEIPT_SHA='67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53'
CURRENT_RECEIPT_SHA='c2b3ec3f8c4ff9859b320cc19c610d17fb1e5d5ac6795d50b709c58f16808dc8'
CURRENT_SOURCE_SHA='14ee3f2d5d64ebdab0d2a10c1ffc2b38e3eadcb6f1ed9f41e0c1b26e63cf3801'
def save(name,data):
    p=HERE/name
    if '--check'in sys.argv:assert p.read_text()==data,name
    else:p.write_text(data)
    print(name,hashlib.sha256(data.encode()).hexdigest(),flush=True)
def main():
    source=HERE/'../historical-indexed-state-replay/source-receipt.json';raw=source.read_bytes();assert hashlib.sha256(raw).hexdigest()==ARCHIVE_RECEIPT_SHA
    manifest=json.loads(raw)
    seed=manifest['selected_seeds']['688'];actual=manifest['actual_children']['691']['sources'][0]['accepted'][0]
    assert actual['row']==688 and actual['ordinal']==1 and len(seed['rows'])==1158
    rows=seed['rows'];packed=b''
    for r in rows:packed+=rb(dict(id=he(r['id']),index=r['index'],value=r['value'],version=r['version'],script=he(r['script']),daa=r['daa'],coinbase=r['coinbase']))
    assert old['root']([rb(dict(id=he(r['id']),index=r['index'],value=r['value'],version=r['version'],script=he(r['script']),daa=r['daa'],coinbase=r['coinbase']))for r in rows]).hex()==seed['root']
    spent=actual['spent'];assert len([r for r in rows if r['id']==spent['id']and r['index']==spent['index']])==1
    own_id=actual['id'];assert all(r['id']!=own_id or r['index']!=0 for r in rows)
    archivePath=P.parent/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
    assert hashlib.sha256(archivePath.read_bytes()).hexdigest()=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
    with gzip.open(archivePath,'rt')as f:cfg=json.loads(next(f));blocks=[json.loads(next(f))for _ in range(689)]
    block=blocks[688]
    assert block['header']['utxoCommitment']==seed['root'] and old['tid'](block['transactions'][1]).hex()==own_id
    # Actual published current corpus, third-party public capture only.
    current_source=(P/'tn10-transaction-evidence/public-body-source.json').read_bytes();assert hashlib.sha256(current_source).hexdigest()==CURRENT_SOURCE_SHA
    current_receipt=(P/'tn10-transaction-evidence/source-receipt.json').read_bytes();assert hashlib.sha256(current_receipt).hexdigest()==CURRENT_RECEIPT_SHA
    cur=json.loads(current_source);cur_r=json.loads(current_receipt);headers=tn['header_source']()
    exact={r['row']:r for r in cur['exact_bodies']}
    rows_tn=[21,26,27,30,37,62,65,99]
    assert set(rows_tn)<=set(exact)
    # Independent canonical synthetic conditional witness containing one
    # covenant-tagged record. Conditional-only no authority minted.
    a=dict(id=bytes([17])*32,index=9,daa=10,value=5,coinbase=False,version=0,script=b'\x51',covenant=None)
    b=dict(id=bytes([34])*32,index=4294967295,daa=11,value=7,coinbase=True,version=1,script=b'\x20\x51',covenant=bytes([51])*32)
    def synthetic_pre(r):
        return rb(r)+(r['covenant']or b'')
    root=old['root']([synthetic_pre(a),synthetic_pre(b)])
    def code(r):
        k=direct_code(r)
        if r['covenant'] is not None:k=k.replace('covenant_id:.None','covenant_id:.Some('+hx(r['covenant'])+')')
        return k
    vm=['namespace kaspa.utxo_availability','fn hex_bytes(s:str)->Vec<u8>{let b:Vec<u8>=[];for i in 0..s.len()/2{let a=s.byte(i*2);let c=s.byte(i*2+1);b.push((if a>=97{a-87}else{a-48})*16+(if c>=97{c-87}else{c-48}))};move b}',
        f'fn conditional_rows()->Vec<kaspa.utxostate.Record>{{[{code(a)},{code(b)}]}}',
        f'fn conditional_anchor()->Anchor{{Anchor{{scope:.CurrentDeclaredRoot,row:1,id:.None,root:{hx(root)},daa:12,expected_count:.None,current_tx:.Some([1u8;32]),current_full:.Some([2u8;32])}}}}']
    vm.append('''test "synthetic correct full content commitment stays conditional, cannot prove availability" {
    let .Ok(s)=verify_complete(conditional_anchor(),conditional_rows()) else{assert false;return}
    let a=Key{id:[17u8;32],index:9};let b=Key{id:[34u8;32],index:4294967295}
    assert full_count(s)==2 && full_bytes(s)==63+1+63+2+32
    let p=content_status(s,a);let .Some(v)=p.record else{assert false;return}
    assert p.content_present && v.amount==5 && !p.authenticated_membership && !p.authenticated_absence
    let q=content_status(s,b);let .Some(w)=q.record else{assert false;return}
    assert w.covenant_id==.Some(hex_bytes("3333333333333333333333333333333333333333333333333333333333333333")) && w.coinbase
    let absent=content_status(s,Key{id:[99u8;32],index:0})
    assert !absent.content_present && !absent.authenticated_absence && !absent.live_admission_allowed
    assert prove_presence(s,a) is .Err(.DeclaredRootOnly)
    assert prove_available(s,[a,b]) is .Err(.DeclaredRootOnly)
}''')
    vm.append('''test "incomplete, duplicate, wrong amount and wrong covenant cannot bind synthetic full root" {
    let r=conditional_rows()
    assert verify_complete(conditional_anchor(),[]) is .Err(.RootMismatch)
    assert verify_complete(conditional_anchor(),[r[0].clone()]) is .Err(.RootMismatch)
    assert verify_complete(conditional_anchor(),[r[0].clone(),r[0].clone()]) is .Err(.DuplicateOutpoint)
    r[0].amount+=1
    assert verify_complete(conditional_anchor(),r) is .Err(.RootMismatch)
    let other=conditional_rows();other[1].covenant_id=.Some([0,1])
    assert verify_complete(conditional_anchor(),other) is .Err(.MalformedRow)
}''')
    native=['namespace kaspa.utxo_availability']
    source_code=old['block_code'](block,688).replace('ArchiveBlock{','kaspa.historical_indexed.ArchiveBlock{')
    native.append(f'fn archive_block()->kaspa.historical_indexed.ArchiveBlock{{{source_code}}}')
    chunks=[f'raw.push_bytes({hx(packed[j:j+16384])})'for j in range(0,len(packed),16384)]
    # Historical test-only canonical packed fixture parser duplicated here
    # without calls into prior package's private test helpers.
    native.append('''fn read_num(a:[u8],at:u64,n:u64)->u64{
    let v:u64=0;for i in 0..n{v=v|(a[at+i].to_u64()<<(8*i))};v
}''')
    native.append('''fn decode_rows(data:[u8])->Vec<kaspa.utxostate.Record>{
    let rows:Vec<kaspa.utxostate.Record>=[];let at:u64=0
    while at<data.len(){
        if data.len()-at<63{return []}
        let n=read_num(data,at+55,8);if n>data.len()-at-63||data[at+52]>1{return []}
        rows.push(kaspa.utxostate.Record{tx_id:data[at..at+32].to_vec(),index:read_num(data,at+32,4).to_u32(),
            amount:read_num(data,at+44,8),script_version:read_num(data,at+53,2).to_u16(),
            script:data[at+63..at+63+n].to_vec(),daa_score:read_num(data,at+36,8),coinbase:data[at+52]==1,covenant_id:.None})
        at+=63+n
    };move rows
}''')
    native.append('fn archive_seed()->Vec<kaspa.utxostate.Record>{\n    let raw:Vec<u8>=[]\n    '+'\n    '.join(chunks)+'\n    decode_rows(raw)\n}')
    native.append(f'''test "native genuine archived source688 complete root availability and original signature" {{
    let .Ok(b)=kaspa.historical_indexed.bind_source(.Custom450,archive_block(),archive_seed()) else{{assert false;return}}
    let .Ok(a)=archive_anchor(b) else{{assert false;return}}
    assert anchor_scope(a)==Scope.ArchiveFixtureRoot && row(a)==688 && expected_root(a)=={hx(he(seed["root"]))}
    let .Ok(s)=verify_complete(a,kaspa.historical_indexed.rows(b)) else{{assert false;return}}
    assert full_count(s)==1158
    let key=Key{{id:{arr(he(spent["id"]))},index:{spent["index"]}}}
    let .Ok(p)=prove_presence(s,key) else{{assert false;return}}
    let .Some(r)=p.record else{{assert false;return}}
    assert p.authenticated_membership && !p.authenticated_absence && r.amount=={spent["value"]}u64 && r.daa_score=={spent["daa"]} && r.coinbase=={str(spent["coinbase"]).lower()}
    let absent=Key{{id:{arr(he(own_id))},index:0}}
    let .Ok(no)=prove_presence(s,absent) else{{assert false;return}}
    assert !no.content_present && no.authenticated_absence && !no.live_admission_allowed
    assert prove_available(s,[key,key]) is .Err(.DuplicateInput)
    assert prove_available(s,[key,absent]) is .Err(.AbsentInput(1))
    let .Ok(verified)=archive_own(b,s,1) else{{assert false;return}}
    assert verified.fixture_only && verified.availability.fixture_authenticated && verified.availability.inputs.len()==1 && !verified.live_admission_allowed
    assert verified.spend.id=={arr(he(own_id))} && verified.spend.fee=={actual["fee"]} && verified.spend.inputs[0].digest=={hx(he(actual["digest"]))}
    assert verify_complete(a,[]) is .Err(.CountMismatch)
    let mutated=kaspa.historical_indexed.rows(b);mutated[0].amount+=1
    assert verify_complete(a,mutated) is .Err(.RootMismatch)
}}''')
    native.append('fn current_headers()->Vec<kaspa.tn10_bundle.Input>{\n    let out:Vec<kaspa.tn10_bundle.Input>=[]\n    '+'\n    '.join(f'out.push(kaspa.tn10_bundle.Input{{id:{hx(he(r["id"]))},preimage:{hx(tn["s"]["header"](r["header"]))}}})'for r in headers)+'\n    move out\n}')
    native.append('fn current_bodies(headers:[kaspa.tn10_bundle.Input])->Vec<kaspa.tn10_tx_evidence.Body>{\n    let out:Vec<kaspa.tn10_tx_evidence.Body>=[]\n    '+'\n    '.join(f'out.push(kaspa.tn10_tx_evidence.Body{{row:{j},header:headers[{j}].preimage.clone(),body:[{",".join(hx(he(x))for x in exact[j]["preimages"])}]}})'for j in rows_tn)+'\n    move out\n}')
    clock=max(int(h['header']['timestamp'])for h in headers)
    r26=next(r for r in cur_r['complete_signature_diagnostics']if r['row']==26);r65=next(r for r in cur_r['complete_signature_diagnostics']if r['row']==65)
    lines=['let h=current_headers()',f'let .Ok(bundle)=kaspa.tn10_bundle.open_bundle(h,{hx(he(tn["BUNDLE_PIN"]))},{clock}) else{{assert false;return}}',
           'let .Ok(c)=kaspa.tn10_tx_evidence.open_capture(bundle,h,current_bodies(h)) else{assert false;return}']
    for r in [r26,r65]:
        j=r['row'];lines +=[f'let .Ok(g{j})=current_gate(c,{j},1,.None) else{{assert false;return}}',
            f'assert g{j}.wait==CurrentWait.MissingAuthenticatedAcceptedPast && g{j}.required_accepted_past_root=={hx(he(headers[j]["header"]["utxoCommitment"]))}',
            f'assert g{j}.actual_signatures_verified==2 && g{j}.all_required_outpoints.len()==2 && g{j}.missing_producer_outpoints.len()==0 && g{j}.authenticated_membership_count==0 && g{j}.authenticated_absence_count==0',
            f'assert !g{j}.authenticated_prestate_available && !g{j}.history_authenticated && !g{j}.coinbase_maturity_verified && !g{j}.sequence_context_verified && !g{j}.live_admission_allowed',
            f'let .Some(e{j})=g{j}.actual_economics else{{assert false;return}};assert e{j}.fee==317600 && e{j}.computed_storage=={r["storage"]} && e{j}.declared_storage=={r["storage"]}',
            f'assert check_current_complete(c,{j},1,[]) is .Err(.RootMismatch)']
        for n,p in enumerate(r['proofs']):
            k=p['need']['outpoint'];lines.append(f'assert g{j}.all_required_outpoints[{n}]==Key{{id:{arr(he(k["id"]))},index:{k["index"]}}}')
    lines+=['let .Ok(partial)=current_gate(c,62,2,.None) else{assert false;return}',
            'assert partial.wait==CurrentWait.MissingProducerOutputs && partial.actual_signatures_verified==1 && partial.all_required_outpoints.len()==88 && partial.missing_producer_outpoints.len()==87 && !partial.live_admission_allowed',
            'let .Ok(actual)=kaspa.tn10_tx_evidence.diagnose(c,26,1) else{assert false;return}',
            'let .Ok(join)=current_gate_from_report(actual,.None) else{assert false;return}',
            'assert join.wait==CurrentWait.MissingAuthenticatedAcceptedPast && join.required_accepted_past_root==g26.required_accepted_past_root',
            'let .Ok(b)=kaspa.historical_indexed.bind_source(.Custom450,archive_block(),archive_seed()) else{assert false;return}',
            'let .Ok(s)=from_archive(b) else{assert false;return}',
            'assert current_gate(c,26,1,.Some(s)) is .Err(.WrongAnchor)']
    native.append('test "native actual TN10 complete genuine signatures remain missing authenticated UTXO state" {\n    '+'\n    '.join(lines)+'\n}')
    receipt=dict(archive_receipt_sha256=ARCHIVE_RECEIPT_SHA,archive=dict(row=688,root=seed['root'],count=1158,spend=actual,own_output_auth_absent=dict(id=own_id,index=0)),
        current_source_sha256=CURRENT_SOURCE_SHA,current_receipt_sha256=CURRENT_RECEIPT_SHA,
        current=[dict(row=j,declared_root=headers[j]['header']['utxoCommitment'],required_context=next(r for r in cur_r['complete_signature_diagnostics']if r['row']==j))for j in(26,65)],
        synthetic_conditional_root=root.hex())
    for name,data in [('public_diagnostic_tests.blood','\n'.join(vm)+'\n'),('native-full-tests.blood.native','\n'.join(native)+'\n'),('source-receipt.json',json.dumps(receipt,indent=2)+'\n')]:save(name,data)
    print('actual archive688',seed['root'],'rows',len(rows),'source own signature',actual['id'],'current exact roots',[(j,headers[j]['header']['utxoCommitment'])for j in(26,65)])
if __name__=='__main__':main()
