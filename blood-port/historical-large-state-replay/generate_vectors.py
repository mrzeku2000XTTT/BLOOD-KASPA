#!/usr/bin/env python3
"""Public actual first nonzero storage-mass boundary from Custom450 archive."""
from pathlib import Path
import runpy,json,hashlib,sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
x=runpy.run_path(str(HERE/'../historical-transaction-replay-later/generate_vectors.py'),run_name='later_oracle')
cfg,blocks,sha=x['load']('goref_custom_pruning_depth','b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970')
arr=x['arr'];hx=x['hx'];rb=x['rb'];rr=x['rr'];block_code=x['block_code'];direct_code=x['direct_code']
def main():
    first=next((i,j,t['storageMass'])for i,b in enumerate(blocks)for j,t in enumerate(b['transactions'][1:],1)if t['storageMass']>0)
    assert first==(641,1,2)
    steps,states,order,stats=x['replay']('Custom450',blocks,645,641,{641,644})
    child=steps[645];assert child['merges']==[644,641,643,642]
    assert all(641 not in order[i]for i in range(642,645))
    assert child['accepted']==4 and child['declined']==0 and child['masses'][0]==8
    assert len(states[641])>1024 and len(states[644])>1024
    source=steps[641]['own'][0];assert source['storage']==2
    required={641,642,643,644,645}
    roster=['namespace kaspa.historical_large','fn expected_hash(c:Corpus,row:u64)->Option<[u8;32]>{','    if c!=Corpus.Custom450{return .None}']
    for i in sorted(required):roster.append(f'    if row=={i}{{return .Some({arr(bytes.fromhex(blocks[i]["header"]["hash"]))})}}')
    roster+=['    .None','}','fn expected_merges(c:Corpus,selected:u64,child:u64)->Option<Vec<u64>>{',
             '    if c==Corpus.Custom450&&selected==644&&child==645{return .Some([641,643,642])}','    .None','}']
    vm=['namespace kaspa.historical_large',f'fn archived_641()->ArchiveBlock{{{block_code(blocks[641],641)}}}']
    n=['namespace kaspa.historical_large','// Actual complete root witnesses are packed canonical UTXO preimages.']
    for i in sorted(required-{641}):n.append(f'fn archived_{i}()->ArchiveBlock{{{block_code(blocks[i],i)}}}')
    for i,rs in states.items():
        raw=b''.join(rb(r)for r in rs)
        lines=['let raw:Vec<u8>=[]']+[f'raw.push_bytes({hx(raw[j:j+16384])})'for j in range(0,len(raw),16384)]+['decode_seed(raw)']
        n.append(f'fn seed_{i}()->Vec<kaspa.utxostate.Record>{{\n    '+'\n    '.join(lines)+'\n}')
    vm.append(f'''test "original row641 nonzero storage signature diagnostic, not rooted state" {{
    let .Ok(b)=check(.Custom450,archived_641()) else{{assert false;return}}
    let .Ok(v)=verify(.Custom450,b,1,[{direct_code(source["spent"])}],{steps[641]["pov"]}) else{{assert false;return}}
    assert v.id=={arr(source["id"])} && v.full_hash=={arr(source["full_hash"])} && v.inputs[0].digest=={hx(source["digest"])}
    assert v.storage==2 && v.fee=={source["fee"]} && v.compute=={source["compute"]} && v.transient=={source["transient"]}
    b.txs[1].storage_mass=0
    assert verify(.Custom450,b,1,[{direct_code(source["spent"])}],{steps[641]["pov"]}) is .Err(.WrongMass(641,1,2,0))
}}''')
    vm.append('''test "large prestate rejects duplicate exact outpoints before authentication" {
    let .Ok(_)=check(.Custom450,archived_641()) else{assert false;return}
    let r=kaspa.utxostate.Record{tx_id:vec([0u8;32]),index:0,amount:1,script_version:0,script:vec([0x51]),daa_score:0,coinbase:false,covenant_id:.None}
    assert bind_source(.Custom450,archived_641(),[r.clone(),r.clone()]) is .Err(.Prestate(641))
    let d=kaspa.utxostate.Diff{add:[],remove:[r.clone(),r.clone()]}
    assert update_rows([r.clone()],d).is_none()
    assert bind_source(.Custom450,archived_641(),[]) is .Err(.RootMismatch(641))
}''')
    n.append(f'''test "native first actual nonzero storage transaction authorized from complete source641 root" {{
    let .Ok(b)=bind_source(.Custom450,archived_641(),seed_641()) else{{assert false;return}}
    assert count(b)=={len(states[641])} && root(b)=={hx(rr(states[641]))}
    let .Ok(v)=verify_own_input(b,1) else{{assert false;return}}
    assert v.id=={arr(source["id"])} && v.full_hash=={arr(source["full_hash"])}
    assert v.inputs[0].digest=={hx(source["digest"])} && v.storage==2 && v.fee=={source["fee"]}
    assert v.inputs[0].spent.tx_id=={hx(source["spent"]["id"])} && v.inputs[0].spent.index=={source["spent"]["index"]} && v.inputs[0].spent.daa_score=={source["spent"]["daa"]}
}}''')
    lines=[f'let .Ok(s)=bind_source(.Custom450,archived_644(),seed_644()) else{{assert false;return}}',
           f'assert count(s)=={len(states[644])} && root(s)=={hx(rr(states[644]))}',
           'let .Ok(p)=accept_child(s,[archived_641(),archived_643(),archived_642()],archived_645()) else{assert false;return}',
           f'assert accepted_count(p)==4 && declined_count(p)==0 && source_count(p)==4 && fees(p)=={child["fees"]} && masses(p)=={arr(child["masses"])}',
           f'let b=child_bound(p);assert count(b)=={child["row_count"]} && root(b)=={hx(child["root"])}']
    for i,s in enumerate(child['sources']):
        a=s['accepted'][0];lines+= [f'let .Some(s{i})=source_receipt(p,{i}) else{{assert false;return}}',
            f'assert s{i}.row=={s["row"]} && s{i}.id=={arr(s["id"])} && s{i}.accepted.len()==1 && s{i}.declined.len()==0',
            f'assert s{i}.accepted[0].id=={arr(a["id"])} && s{i}.accepted[0].full_hash=={arr(a["full_hash"])} && s{i}.accepted[0].storage==2 && s{i}.accepted[0].fee=={a["fee"]}',
            f'assert s{i}.accepted[0].inputs[0].digest=={hx(a["digest"])} && s{i}.accepted[0].inputs[0].spent.tx_id=={hx(a["spent"]["id"])} && s{i}.accepted[0].inputs[0].spent.index=={a["spent"]["index"]} && s{i}.accepted[0].inputs[0].spent.daa_score=={a["spent"]["daa"]}']
    lines += ['let .Ok(rebuilt)=bind_source(.Custom450,archived_645(),rows(b)) else{assert false;return}','assert root(rebuilt)==root(b) && count(rebuilt)==count(b)','let own=own_spends(p);assert own.len()==1',f'assert own[0].id=={arr(child["own"][0]["id"])} && own[0].inputs[0].digest=={hx(child["own"][0]["digest"])}']
    n.append('test "native actual first nonzero storage source accepted in original child645" {\n    '+'\n    '.join(lines)+'\n}')
    manifest=dict(archive_sha256=sha,config=cfg,first_nonzero_source=dict(row=641,ordinal=1,mass=2,own=source,prestate_root=rr(states[641]),rows=states[641]),
        selected_seed=dict(row=644,root=rr(states[644]),rows=states[644]),first_accepting_child=child,prefix_stats=stats)
    for name,data in [('archive_roster.blood','\n'.join(roster)+'\n'),('public_diagnostic_tests.blood','\n'.join(vm)+'\n'),('native-full-tests.blood.native','\n'.join(n)+'\n'),('source-receipt.json',json.dumps(x['conv'](manifest),indent=2)+'\n')]:
        p=HERE/name
        if '--check' in sys.argv:assert p.read_text()==data,name
        else:p.write_text(data)
        print(name,hashlib.sha256(data.encode()).hexdigest(),flush=True)
    print('first nonzero source641 complete rows',len(states[641]),'root',rr(states[641]).hex(),'selected644 count',len(states[644]),'root',rr(states[644]).hex(),'child645',child['row_count'],child['root'].hex(),'fees',child['fees'],'masses',child['masses'])
if __name__=='__main__':main()
