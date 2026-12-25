#!/usr/bin/env python3
"""Pinned mempool policy + original public fixture transaction tests."""
from pathlib import Path
import hashlib,json,gzip,runpy,sys,copy
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;P=HERE.parent;ROOT=P.parent
old=runpy.run_path(str(P/'historical-transaction-acceptance/generate_vectors.py'),run_name='archive_ref')
tn=runpy.run_path(str(P/'tn10-transaction-evidence/generate_vectors.py'),run_name='current_ref')
body=old['body'];arr=old['arr'];hx=old['hx'];he=bytes.fromhex;rb=old['rb']
def source(name,want):
    p=P/name;raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==want;return json.loads(raw)
def save(name,data):
    f=HERE/name
    if '--check'in sys.argv:assert f.read_text()==data,name
    else:f.write_text(data)
    print(name,hashlib.sha256(data.encode()).hexdigest(),flush=True)
def main():
    refs={x:hashlib.sha256((ROOT/x).read_bytes()).hexdigest()for x in [
      'mining/src/mempool/config.rs','mining/src/mempool/check_transaction_standard.rs','mining/src/mempool/check_transaction_limits.rs',
      'mining/src/mempool/validate_and_insert_transaction.rs','mining/src/mempool/replace_by_fee.rs',
      'mining/src/mempool/model/frontier/feerate_key.rs','mining/src/mempool/model/orphan_pool.rs','mining/src/mempool/populate_entries_and_try_validate.rs',
      'consensus/core/src/mass/mod.rs','crypto/txscript/src/script_class.rs','crypto/txscript/src/lib.rs']}
    ar=source('historical-indexed-state-replay/source-receipt.json','67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53')
    ts=source('tn10-transaction-evidence/public-body-source.json','14ee3f2d5d64ebdab0d2a10c1ffc2b38e3eadcb6f1ed9f41e0c1b26e63cf3801')
    tr=source('tn10-transaction-evidence/source-receipt.json','c2b3ec3f8c4ff9859b320cc19c610d17fb1e5d5ac6795d50b709c58f16808dc8')
    ap=ROOT/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
    assert hashlib.sha256(ap.read_bytes()).hexdigest()=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
    with gzip.open(ap,'rt')as f:cfg=json.loads(next(f));blocks=[json.loads(next(f))for _ in range(1985)]
    a=ar['actual_children']['691']['sources'][0]['accepted'][0];z=ar['actual_children']['1989']['sources'][0]['accepted'][0]
    assert a['row']==688 and z['row']==1984 and z['storage']==4583
    seed_a=ar['selected_seeds']['688'];seed_z=ar['selected_seeds']['1984']
    assert all(r['id']!=z['spent']['id'] or r['index']!=z['spent']['index'] for r in seed_a['rows'])
    assert any(r['id']==z['spent']['id'] and r['index']==z['spent']['index'] for r in seed_z['rows'])
    raw_a=body['full'](blocks[688]['transactions'][1]);raw_z=body['full'](blocks[1984]['transactions'][1])
    # Deliberately mutated actual transaction as negative conflict/orphan
    # only. Existing witness is reused unchanged, no new signature supplied.
    ma=copy.deepcopy(blocks[688]['transactions'][1]);ma['outputs'][0]['value']-=1;raw_mut=body['full'](ma)
    mz=copy.deepcopy(blocks[1984]['transactions'][1]);mz['outputs'][0]['value']-=1;orphan_mut=body['full'](mz)
    assert body['txid'](ma).hex()!=a['id'] and body['txid'](mz).hex()!=z['id']
    vm=['namespace kaspa.mempool_validation','fn hex_bytes(s:str)->Vec<u8>{let b:Vec<u8>=[];for i in 0..s.len()/2{let a=s.byte(i*2);let c=s.byte(i*2+1);b.push((if a>=97{a-87}else{a-48})*16+(if c>=97{c-87}else{c-48}))};move b}']
    fees=[(250,3,3),(100,100000,10000),(500000,100000,50000000),(1500,5000,7500),(1500,3000,4500),(1500,1000,1500),(782,5000,3910),(782,3000,2346),(782,2550,1994)]
    vm.append('test "pinned Rust relay fee vectors and exact TN10 normalized transient" {\n    '+'\n    '.join(f'assert minimum_fee({size},{fee})=={want}'for size,fee,want in fees)+'''
    assert normalized_transient(0)==0 && normalized_transient(1)==1 && normalized_transient(3)==2
    assert fee_mass(100,300)==150 && normalized_mass(100,300,200)==200
    assert minimum_fee(std.u64.MAX,std.u64.MAX)==18446744073709551
    assert standard_relay(14999,100,300,strict_policy()) is .Err(.RejectInsufficientTransientFee(14999,15000))
    assert standard_relay(15000,100,300,strict_policy()) is .Ok(_)
    assert standard_relay(9999,100,100,strict_policy()) is .Err(.RejectInsufficientComputeFee(9999,10000))
    assert standard_relay(1,100,300,permissive_policy()) is .Ok(_)
}''')
    vm.append('''test "pinned script standard class and P2SH scanner boundaries" {
    let pk=hex_bytes("204a23f5eef4b2dead811c7efb4f1afbd8df845e804b6c36a4001fc096e13f8151ac")
    let ecdsa=hex_bytes("21fd4a23f5eef4b2dead811c7efb4f1afbd8df845e804b6c36a4001fc096e13f8151ab")
    let p2sh=hex_bytes("aa204a23f5eef4b2dead811c7efb4f1afbd8df845e804b6c36a4001fc096e13f815187")
    assert script_class(0,pk)==ScriptClass.PubKey && script_class(1,pk)==ScriptClass.NonStandard
    assert script_class(0,ecdsa)==ScriptClass.PubKeyEcdsa && script_class(0,p2sh)==ScriptClass.ScriptHash
    assert script_class(0,[0x51])==ScriptClass.NonStandard
    assert p2sh_sigops([2,0x5f,0xae],0,p2sh)==.Ok(15)
    assert p2sh_sigops([2,0x60,0xae],0,p2sh)==.Ok(16)
    assert p2sh_sigops([4,2,0x10,0,0xae],0,p2sh)==.Ok(16)
    assert p2sh_sigops([3,0xac,0xd7,0xd8],0,p2sh)==.Ok(3)
    assert p2sh_sigops([1,0xae],0,p2sh)==.Ok(20)
    assert p2sh_sigops([0x4c],0,p2sh)==.Ok(0)
    assert p2sh_sigops([1,0xac],0,pk)==.Ok(0)
}''')
    vm.append('''test "exact bounded mempool fee rate ordering and separate dimensional limits" {
    let a=Rank{fee:100,mass:10,id:[1u8;32]};let b=Rank{fee:200,mass:20,id:[2u8;32]}
    let c=Rank{fee:201,mass:20,id:[3u8;32]}
    assert rate_cmp(a,b)==std.Ordering.Equal && rank_cmp(b,a)==std.Ordering.Greater
    assert rate_cmp(c,b)==std.Ordering.Greater
    let d=Rank{fee:200,mass:20,id:[3u8;32]};assert rank_cmp(d,b)==std.Ordering.Greater
    let w=Rank{fee:std.u64.MAX,mass:std.u64.MAX-1,id:[1u8;32]}
    let q=Rank{fee:std.u64.MAX-1,mass:std.u64.MAX,id:[2u8;32]}
    assert rate_cmp(w,q)==std.Ordering.Greater
    assert noncontextual_limits(1000000000,500000,1000000) is .Ok(_)
    assert noncontextual_limits(1000000001,1,1) is .Err(.RejectGas)
    assert noncontextual_limits(0,500001,1) is .Err(.RejectComputeMass)
    assert noncontextual_limits(0,1,1000001) is .Err(.RejectTransientMass)
    assert contextual_storage_limit(500000) is .Ok(_) && contextual_storage_limit(500001) is .Err(.RejectStorageMass)
}''')
    # Actual 688 canonical source prepare is a lightweight independent VM
    # identity/isolation/mass witness, not an available input or ready tx.
    vm.append(f'''test "actual public archived source688 canonical prepare only" {{
    let .Ok(c)=prepare({hx(raw_a)}) else{{assert false;return}}
    assert candidate_id(c)=={arr(he(a["id"]))} && candidate_full(c)=={arr(he(a["full_hash"]))}
    assert c.compute=={a["compute"]} && c.transient=={a["transient"]}
    assert output_standard(c,strict_policy()) is .Ok(_)
}}''')
    native=['namespace kaspa.mempool_validation']
    native.append('''fn read_num(a:[u8],at:u64,n:u64)->u64{
    let v:u64=0;for i in 0..n{v=v|(a[at+i].to_u64()<<(8*i))};v
}
fn decode_rows(data:[u8])->Vec<kaspa.utxostate.Record>{
    let rows:Vec<kaspa.utxostate.Record>=[];let at:u64=0
    while at<data.len(){
       if data.len()-at<63{return []};let n=read_num(data,at+55,8);if n>data.len()-at-63||data[at+52]>1{return []}
       rows.push(kaspa.utxostate.Record{tx_id:data[at..at+32].to_vec(),index:read_num(data,at+32,4).to_u32(),amount:read_num(data,at+44,8),
       script_version:read_num(data,at+53,2).to_u16(),script:data[at+63..at+63+n].to_vec(),daa_score:read_num(data,at+36,8),coinbase:data[at+52]==1,covenant_id:.None})
       at+=63+n
    };move rows
}''')
    for row in [688,687,689,690,691,1984]:
        code=old['block_code'](blocks[row],row).replace('ArchiveBlock{','kaspa.historical_indexed.ArchiveBlock{')
        native.append(f'fn ab{row}()->kaspa.historical_indexed.ArchiveBlock{{{code}}}')
    for seed in (seed_a,seed_z):
        rs=seed['rows'];row=seed['row']
        raw=b''.join(rb(dict(id=he(r['id']),index=r['index'],value=r['value'],version=r['version'],script=he(r['script']),daa=r['daa'],coinbase=r['coinbase']))for r in rs)
        native.append(f'fn seed{row}()->Vec<kaspa.utxostate.Record>{{\n    let raw:Vec<u8>=[]\n    '+'\n    '.join(f'raw.push_bytes({hx(raw[j:j+16384])})'for j in range(0,len(raw),16384))+'\n    decode_rows(raw)\n}')
    native.append(f'''test "native genuine archive mempool readiness policy duplicate and invalid conflict" {{
    let .Ok(b)=kaspa.historical_indexed.bind_source(.Custom450,ab688(),seed688()) else{{assert false;return}}
    let .Ok(s)=kaspa.utxo_availability.from_archive(b) else{{assert false;return}}
    let .Ok(c)=prepare({hx(raw_a)}) else{{assert false;return}}
    let opts=Options{{allow_orphan:true,rbf:.Forbidden}}
    let .Ok(strict)=new_fixture_pool(b,s,strict_policy()) else{{assert false;return}}
    assert submit_fixture(strict,b,s,c,opts) is .Err(.RejectInsufficientComputeFee(1,203600))
    assert ready_count(strict)==0 && orphan_count(strict)==0
    let .Ok(pool)=new_fixture_pool(b,s,permissive_policy()) else{{assert false;return}}
    assert submit_fixture(pool,b,s,c,Options{{allow_orphan:true,rbf:.Mandatory}}) is .Err(.RejectRbfNoDoubleSpend)
    let .Ok(t)=submit_fixture(pool,b,s,c,opts) else{{assert false;return}}
    let r=outcome(t);let next=next_pool(t)
    assert r.disposition==Disposition.ReadyFixture && !r.live_admission_allowed && ready_count(next)==1&&ready_count(pool)==0
    let .Some(rank)=r.rank else{{assert false;return}};assert rank.fee==1&&rank.mass==2036
    assert ready_order(next)==[rank] && submit_fixture(next,b,s,c,opts) is .Err(.RejectDuplicate)
    let .Ok(mutant)=prepare({hx(raw_mut)}) else{{assert false;return}}
    assert submit_fixture(next,b,s,mutant,opts) is .Err(.RejectConflict)
    assert submit_fixture(next,b,s,mutant,Options{{allow_orphan:true,rbf:.Allowed}}) is .Err(.InvalidSignature(0))
    assert ready_count(next)==1 && ready_order(next)==[rank]
    let .Ok(proof)=kaspa.historical_indexed.accept_child(b,[ab690(),ab687(),ab689()],ab691()) else{{assert false;return}}
    let child=kaspa.historical_indexed.child_bound(proof)
    let .Ok(child_state)=kaspa.utxo_availability.from_archive(child) else{{assert false;return}}
    let .Ok(child_pool)=new_fixture_pool(child,child_state,permissive_policy()) else{{assert false;return}}
    let .Ok(accepted)=register_archive_accepted(child_pool,proof) else{{assert false;return}}
    assert accepted_count(accepted)==4
    assert submit_fixture(accepted,child,child_state,c,opts) is .Err(.RejectAlreadyAccepted)
}}''')
    native.append(f'''test "native genuine later archive candidate earlier root orphan then exact later rooted recheck" {{
    let .Ok(b)=kaspa.historical_indexed.bind_source(.Custom450,ab688(),seed688()) else{{assert false;return}}
    let .Ok(s)=kaspa.utxo_availability.from_archive(b) else{{assert false;return}}
    let .Ok(c)=prepare({hx(raw_z)}) else{{assert false;return}}
    let .Ok(pool)=new_fixture_pool(b,s,permissive_policy()) else{{assert false;return}}
    assert submit_fixture(pool,b,s,c,Options{{allow_orphan:false,rbf:.Forbidden}}) is .Err(.RejectDisallowedOrphan)
    let opts=Options{{allow_orphan:true,rbf:.Forbidden}}
    let .Ok(t)=submit_fixture(pool,b,s,c,opts) else{{assert false;return}}
    let old=next_pool(t);let r=outcome(t)
    assert r.disposition==Disposition.OrphanFixture && !r.live_admission_allowed && ready_count(old)==0 && orphan_count(old)==1
    assert r.missing==[kaspa.utxo_availability.Key{{id:{arr(he(z["spent"]["id"]))},index:{z["spent"]["index"]}}}]
    assert submit_fixture(old,b,s,c,opts) is .Err(.RejectDuplicateOrphan)
    let .Ok(mutant)=prepare({hx(orphan_mut)}) else{{assert false;return}}
    assert submit_fixture(old,b,s,mutant,opts) is .Err(.RejectDoubleSpendOrphan)
    let .Ok(later)=kaspa.historical_indexed.bind_source(.Custom450,ab1984(),seed1984()) else{{assert false;return}}
    let .Ok(state)=kaspa.utxo_availability.from_archive(later) else{{assert false;return}}
    let .Ok(next)=new_fixture_pool(later,state,permissive_policy()) else{{assert false;return}}
    let .Ok(promote)=retry_orphan(old,next,later,state,candidate_id(c),opts) else{{assert false;return}}
    let now=next_pool(promote);let r2=outcome(promote);let .Some(rank)=r2.rank else{{assert false;return}}
    assert r2.disposition==Disposition.ReadyFixture && rank.fee==1 && rank.mass==4583 && !r2.live_admission_allowed
    assert ready_count(now)==1 && orphan_count(now)==0 && orphan_count(old)==1
}}''')
    headers=tn['header_source']();ex={b['row']:b for b in ts['exact_bodies']};rows_tn=[21,26,62,65,99]
    native.append('fn current_headers()->Vec<kaspa.tn10_bundle.Input>{\n    let out:Vec<kaspa.tn10_bundle.Input>=[]\n    '+'\n    '.join(f'out.push(kaspa.tn10_bundle.Input{{id:{hx(he(r["id"]))},preimage:{hx(tn["s"]["header"](r["header"]))}}})'for r in headers)+'\n    move out\n}')
    native.append('fn current_bodies(h:[kaspa.tn10_bundle.Input])->Vec<kaspa.tn10_tx_evidence.Body>{\n    let out:Vec<kaspa.tn10_tx_evidence.Body>=[]\n    '+'\n    '.join(f'out.push(kaspa.tn10_tx_evidence.Body{{row:{j},header:h[{j}].preimage.clone(),body:[{",".join(hx(he(x))for x in ex[j]["preimages"])}]}})'for j in rows_tn)+'\n    move out\n}')
    clock=max(int(h['header']['timestamp'])for h in headers)
    nlines=['let h=current_headers()',f'let .Ok(bundle)=kaspa.tn10_bundle.open_bundle(h,{hx(he(tn["BUNDLE_PIN"]))},{clock}) else{{assert false;return}}',
            'let .Ok(c)=kaspa.tn10_tx_evidence.open_capture(bundle,h,current_bodies(h)) else{assert false;return}']
    for row in [26,65]:
        traw=he(ex[row]['preimages'][1]);t=tn['parse'](traw);mc,mt,ms=body['mass'](t);minimum=max(mc,(mt+1)//2)*100
        assert minimum==315400
        nlines +=[f'let .Ok(r{row})=evaluate_current(c,{row},1,{hx(traw)},strict_policy()) else{{assert false;return}}',
            f'assert r{row}.compute=={mc} && r{row}.transient=={mt} && r{row}.declared_storage=={ms} && r{row}.minimum_relay_fee==315400 && r{row}.fee_policy_checked && r{row}.fee_policy_passed',
            f'assert r{row}.availability.actual_signatures_verified==2 && r{row}.availability.wait==kaspa.utxo_availability.CurrentWait.MissingAuthenticatedAcceptedPast && !r{row}.live_admission_allowed',
            f'let .Some(k{row})=r{row}.rank else{{assert false;return}};assert k{row}.fee==317600 && k{row}.mass==3154']
    nlines +=['assert rate_cmp(k26,k65)==std.Ordering.Equal && rank_cmp(k26,k65)!=std.Ordering.Equal',
        f'let .Ok(partial)=evaluate_current(c,62,2,{hx(he(ex[62]["preimages"][2]))},strict_policy()) else{{assert false;return}}',
        'assert !partial.fee_policy_checked && partial.rank.is_none() && !partial.live_admission_allowed && partial.availability.wait==kaspa.utxo_availability.CurrentWait.MissingProducerOutputs']
    native.append('test "native actual signed TN10 multi input standard mempool policy but unavailable state" {\n    '+'\n    '.join(nlines)+'\n}')
    receipt=dict(reference_sha256=refs,archive688=a,archive1984=z,orphan_earlier_root=seed_a['root'],later_root=seed_z['root'],
        earlier_orphan_is_counterfactual=True,actual_current=[r for r in tr['complete_signature_diagnostics']if r['row']in(26,65)],
        synthetic_conflict_original_signature_reused_only_negative=True,source_scope='public immutable actual witnesses; fixture local mempool only')
    for n,data in [('public_diagnostic_tests.blood','\n'.join(vm)+'\n'),('native-full-tests.blood.native','\n'.join(native)+'\n'),('source-receipt.json',json.dumps(receipt,indent=2)+'\n')]:save(n,data)
    print('archive ready fee1 mass2036, archive earlier orphan genuine later fee1 mass4583; current genuine distinct both fee317600 max normalized mass3154, unavailable state')
if __name__=='__main__':main()
