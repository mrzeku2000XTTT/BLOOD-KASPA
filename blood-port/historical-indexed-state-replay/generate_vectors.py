#!/usr/bin/env python3
"""Actual later positive-storage samples and 5000-row rooted indexed replay."""
from pathlib import Path
import runpy,json,hashlib,sys,collections
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
x=runpy.run_path(str(HERE/'../historical-transaction-replay-later/generate_vectors.py'),run_name='later_oracle')
body=x['body'];hb=x['hb'];full=x['full'];tid=x['tid'];txhash=x['txhash'];rr=x['rr'];rb=x['rb'];ptr=x['ptr'];outrows=x['outrows'];arr=x['arr'];hx=x['hx'];block_code=x['block_code'];direct_code=x['direct_code'];he=x['he'];P=x['P'];element=x['element'];inverse=x['inverse'];root_of=x['root_of'];plusm=x['plusm'];verify=x['verify_archive']
# Complete previous exact audit checked all original genuine signatures, roots,
# and all source acceptance contexts. This independent reconstruction rechecks
# all roots/amounts/mass and target witness signatures; it does not re-run
# every earlier elliptic-curve signature in the full corpus unnecessarily.
AUDIT=HERE/'../historical-transaction-replay-later/complete-corpus-audit.json'
AUDIT_SHA='f1a9d9d75e8fb8c1750b4459a538a203dbdd356b5e641a8451f5d0f665f28f55'
WINDOWS=[(688,[691]),(1984,[1989,1990]),(4994,[4996,5000])]
DIAG=[687,1983,1987,5000]
SEEDS={s for s,_ in WINDOWS}
CAPTURE={i for _,rows in WINDOWS for i in rows}
OWN=DIAG+list(SEEDS)+list(CAPTURE)
def reconstruct(blocks):
    ids={b['header']['hash']:i for i,b in enumerate(blocks)}
    parents=[[]]+[[ids[h]for h in b['header']['parentsByLevel'][0]]for b in blocks[1:]]
    work=[(int(b['header']['blueWork'],16),b['header']['hash'])for b in blocks]
    selected=[None]+[max(ps,key=lambda j:work[j])for ps in parents[1:]]
    assert all(selected[i]==parents[i][0]for i in range(1,len(blocks)))
    remain=collections.Counter(selected[1:]);live={0:({},1)};past=[1]
    seeds={};steps={};own_proofs={};max_count=0;accepts=0;last_count=0
    def bits(n):
        while n:y=n&-n;n-=y;yield y.bit_length()-1
    def update(state,acc,remove,add):
        for r in remove:assert state.pop(ptr(r))==r;acc=acc*inverse(rb(r))%P
        for r in add:
            assert ptr(r)not in state;state[ptr(r)]=r;acc=acc*element(rb(r))%P
        return acc
    def spend(t,view,pov,row,j,proof=False):
        assert t['version']==0 and len(t['inputs'])==1 and t['lockTime']==0 and t['subnetworkId']==bytes(20).hex() and t['gas']==0 and t['payload']==''
        i=t['inputs'][0];p=i['previousOutpoint'];k=he(p['transactionId']),p['index']
        old=view[k];assert pov>=old['daa'] and(not old['coinbase'] or pov-old['daa']>=200)
        assert i['sequence']==0 and i['computeBudget']==0 and i['sigOpCount']==1
        assert old['version']==0 and len(old['script'])==34 and old['script'][0]==32 and old['script'][-1]==0xac
        outs=[(o['value'],he(o['scriptPublicKey'])[2:])for o in t['outputs']]
        assert all(v>0 for v,_ in outs) and old['value']>=sum(v for v,_ in outs)
        assert all(he(o['scriptPublicKey'])[:2]==bytes(2) and o['covenant']is None for o in t['outputs'])
        mass=max(0,sum(10000*((63+len(s)+99)//100)**2//v for v,s in outs)-10000//old['value'])
        assert mass==t['storageMass'],(row,mass,t['storageMass'])
        if proof:return verify(t,[old],pov,row,j)
        return dict(spent=old,add=outrows(t,pov,False,row))
    for row,b in enumerate(blocks):
        h=b['header']
        assert body['blake'](hb(h),b'BlockHash').hex()==h['hash']
        assert body['merkle']([txhash(t)for t in b['transactions']]).hex()==h['hashMerkleRoot']
        if row==0:assert root_of(1).hex()==h['utxoCommitment'];continue
        sp=selected[row];mask=1<<row
        for p in parents[row]:mask|=past[p]
        past.append(mask);merges=[sp]+sorted(bits(mask&~past[sp]&~(1<<row)),key=lambda j:work[j])
        pov=h['daaScore'];base,acc=live[sp];view=base.copy();cb=outrows(blocks[sp]['transactions'][0],pov,True,sp)
        acc=update(view,acc,[],cb);sr=[]
        for source in merges:
            accepted=[];remove=[];add=[]
            for j,t in enumerate(blocks[source]['transactions'][1:],1):
                a=spend(t,view,pov,source,j,row in CAPTURE);accepted.append(a);remove.append(a['spent']);add+=a['add'];accepts+=1
            acc=update(view,acc,remove,add)
            if row in CAPTURE:sr.append(dict(row=source,id=he(blocks[source]['header']['hash']),accepted=accepted,declined=[],fees=sum(a['fee']for a in accepted),masses=plusm(accepted)))
        root=root_of(acc);assert root.hex()==h['utxoCommitment'],(row,root.hex(),h['utxoCommitment'])
        own=[spend(t,view,pov,row,j,row in OWN)for j,t in enumerate(b['transactions'][1:],1)]
        if row in OWN:own_proofs[row]=dict(row=row,pov=pov,root=root,count=len(view),own=own)
        if row in SEEDS:
            rs=list(view.values());assert rr(rs)==root
            seeds[row]=dict(row=row,root=root,rows=rs)
        if row in CAPTURE:
            flat=[a for s in sr for a in s['accepted']]
            steps[row]=dict(row=row,selected=sp,merges=merges,pov=pov,header=he(h['hash']),root=root,row_count=len(view),rows=list(view.values()),coinbase_add=cb,
                            sources=sr,own=own,accepted=len(flat),declined=0,fees=sum(a['fee']for a in flat),masses=plusm(flat))
        max_count=max(max_count,len(view));last_count=len(view)
        remain[sp]-=1
        if remain[sp]==0:del live[sp]
        if remain[row]:live[row]=(view,acc)
        if row%1000==0:print('independent reconstructed',row,'actual roots; rows',len(view),flush=True)
    assert not live
    return seeds,steps,own_proofs,dict(all_root_matches=len(blocks),accepted_evaluations=accepts,max_state_count=max_count,final_state_count=last_count,final_root=blocks[-1]['header']['utxoCommitment'])
def save(name,data):
    p=HERE/name
    if '--check'in sys.argv:assert p.read_text()==data,name
    else:p.write_text(data)
    print(name,hashlib.sha256(data.encode()).hexdigest(),flush=True)
def main():
    tape=AUDIT.read_bytes();assert hashlib.sha256(tape).hexdigest()==AUDIT_SHA
    audit=json.loads(tape)['Custom450']['replay'];assert audit['own_signature_checks']==4789 and audit['declined_source_evaluations']==0
    cfg,blocks,sha=x['load']('goref_custom_pruning_depth','b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970')
    nonzero=[(t['storageMass'],i,j,len(t['outputs']))for i,b in enumerate(blocks)for j,t in enumerate(b['transactions'][1:],1)if t['storageMass']>0]
    first_one=next(q for q in nonzero if q[3]==1);max_mass=max(q[0]for q in nonzero)
    assert first_one==(1667,687,1,1) and max_mass==4722 and len(nonzero)==111
    seeds,steps,own,stats=reconstruct(blocks)
    assert stats['all_root_matches']==audit['root_matched_rows'] and stats['accepted_evaluations']==audit['accepted_source_evaluations'] and stats['max_state_count']==audit['max_state_rows'] and stats['final_root']==audit['last_root']
    assert steps[691]['merges']==[688,690,687,689] and steps[1989]['merges']==[1984,1983] and steps[1990]['merges']==[1989,1987,1985,1988,1986]
    assert steps[4996]['merges']==[4994,4991,4992,4993] and steps[5000]['merges']==[4996,4995]
    assert stats['final_state_count']==steps[5000]['row_count']==6820
    required=set(SEEDS)|CAPTURE|set(DIAG)
    for step in steps.values():required.update(step['merges'])
    roster=['namespace kaspa.historical_indexed','fn expected_hash(c:Corpus,row:u64)->Option<[u8;32]>{','    if c!=Corpus.Custom450{return .None}']
    for i in sorted(required):roster.append(f'    if row=={i}{{return .Some({arr(he(blocks[i]["header"]["hash"]))})}}')
    roster+=['    .None','}','fn expected_merges(c:Corpus,selected:u64,child:u64)->Option<Vec<u64>>{']
    for i,s in steps.items():roster.append(f'    if c==Corpus.Custom450&&selected=={s["selected"]}&&child=={i}{{return .Some({arr(s["merges"][1:])})}}')
    roster+=['    .None','}']
    vm=['namespace kaspa.historical_indexed']
    native=['namespace kaspa.historical_indexed','// Real complete state seeds packed as exact public UTXO preimages.']
    for i in sorted(required):
        code=f'fn archived_{i}()->ArchiveBlock{{{block_code(blocks[i],i)}}}'
        (vm if i in DIAG else native).append(code)
    for i,s in sorted(seeds.items()):
        raw=b''.join(rb(r)for r in s['rows'])
        lines=['let raw:Vec<u8>=[]']+[f'raw.push_bytes({hx(raw[j:j+16384])})'for j in range(0,len(raw),16384)]+['decode_seed(raw)']
        native.append(f'fn seed_{i}()->Vec<kaspa.utxostate.Record>{{\n    '+'\n    '.join(lines)+'\n}')
    for i in DIAG:
        a=own[i]['own'][0]
        vm.append(f'''test "actual original source row{i} indexed one-record diagnostic, not rooted state" {{
    let .Ok(b)=check(.Custom450,archived_{i}()) else{{assert false;return}}
    let .Ok(index)=index_from_rows([{direct_code(a["spent"])}]) else{{assert false;return}}
    let .Ok(v)=verify(.Custom450,b,1,index,{own[i]["pov"]}) else{{assert false;return}}
    assert v.id=={arr(a["id"])} && v.full_hash=={arr(a["full_hash"])} && v.inputs[0].digest=={hx(a["digest"])}
    assert v.storage=={a["storage"]} && v.fee=={a["fee"]} && v.compute=={a["compute"]} && v.transient=={a["transient"]}
}}''')
    for i,s in steps.items():
        others=','.join(f'archived_{j}()'for j in s['merges'][1:])
        lines=[f'let .Ok(p)=accept_child(selected,[{others}],archived_{i}()) else{{return .None}}',
               f'if !(fees(p)=={s["fees"]} && masses(p)=={arr(s["masses"])} && accepted_count(p)=={s["accepted"]} && declined_count(p)==0 && source_count(p)=={len(s["sources"])}){{return .None}}',
               f'let b=child_bound(p);if !(count(b)=={s["row_count"]} && root(b)=={hx(s["root"])}){{return .None}}',
               f'let cb=coinbase_diff(p);if !(cb.remove.len()==0&&cb.add.len()=={len(s["coinbase_add"])}){{return .None}}',
               f'for r in cb.add{{if !r.coinbase||r.daa_score!={s["pov"]}{{return .None}}}}']
        for q,src in enumerate(s['sources']):
            a=src['accepted'][0];v=f's{q}.accepted[0]'
            lines += [f'let .Some(s{q})=source_receipt(p,{q}) else{{return .None}}',
                      f'if !(s{q}.row=={src["row"]} && s{q}.id=={arr(src["id"])} && s{q}.accepted.len()==1 && s{q}.declined.len()==0 && s{q}.fees=={src["fees"]}){{return .None}}',
                      f'if !({v}.id=={arr(a["id"])}&&{v}.full_hash=={arr(a["full_hash"])}&&{v}.ordinal=={a["ordinal"]}&&{v}.storage=={a["storage"]}&&{v}.fee=={a["fee"]}){{return .None}}',
                      f'if !({v}.inputs[0].digest=={hx(a["digest"])}&&{v}.inputs[0].spent.tx_id=={hx(a["spent"]["id"])}&&{v}.inputs[0].spent.index=={a["spent"]["index"]}&&{v}.inputs[0].spent.daa_score=={a["spent"]["daa"]}){{return .None}}']
        a=s['own'][0];lines +=[f'let own=own_spends(p);if own.len()!=1{{return .None}}',
                              f'if !(own[0].id=={arr(a["id"])}&&own[0].inputs[0].digest=={hx(a["digest"])}&&own[0].storage=={a["storage"]}){{return .None}}','.Some(b.clone())']
        native.append(f'fn verify_child_{i}(selected:Bound)->Option<Bound>{{\n    '+'\n    '.join(lines)+'\n}')
    for seed,children in WINDOWS:
        lines=[f'let .Ok(b{seed})=bind_source(.Custom450,archived_{seed}(),seed_{seed}()) else{{assert false;return}}',
               f'assert count(b{seed})=={len(seeds[seed]["rows"])} && root(b{seed})=={hx(seeds[seed]["root"])}']
        prev=seed
        for i in children:
            lines += [f'let .Some(b{i})=verify_child_{i}(b{prev}) else{{assert false;return}}',f'assert count(b{i})=={steps[i]["row_count"]}'];prev=i
        lines += [f'assert count(b{seed})=={len(seeds[seed]["rows"])} && root(b{seed})=={hx(seeds[seed]["root"])}',
                  f'let .Ok(rebuilt)=bind_source(.Custom450,archived_{prev}(),rows(b{prev})) else{{assert false;return}}',
                  f'assert root(rebuilt)==root(b{prev}) && count(rebuilt)==count(b{prev})']
        title='native final original custom row5000 indexed UTXO replay'if prev==5000 else f'native actual positive storage rooted row{prev} indexed UTXO replay'
        native.append(f'test "{title}" {{\n    '+'\n    '.join(lines)+'\n}')
    native.append('''test "native full 8192-row indexed lookup and atomic 256-row diff" {
    let r:Vec<kaspa.utxostate.Record>=[]
    for i in 0..8192{let n=(i*7919)%8192;r.push(synthetic_row(n,n.to_u32(),n+1))}
    let .Ok(s)=index_from_rows(r) else{assert false;return}
    assert index_count(s)==8192 && index_payload(s)==8192*64
    for i in 0..8192{let .Some(row)=index_lookup(s,synthetic_row(i,0,1).tx_id,i.to_u32()) else{assert false;return};assert row.amount==i+1}
    let remove:Vec<kaspa.utxostate.Record>=[];let add:Vec<kaspa.utxostate.Record>=[]
    for i in 0..256{remove.push(synthetic_row(i,i.to_u32(),i+1));add.push(synthetic_row(8192+i,i.to_u32(),10000+i))}
    let .Ok(next)=index_apply(s,kaspa.utxostate.Diff{remove:remove.clone(),add:add.clone()}) else{assert false;return}
    assert index_count(next)==8192 && index_count(s)==8192
    for i in 0..256{assert index_lookup(next,remove[i].tx_id,remove[i].index).is_none();let .Some(q)=index_lookup(next,add[i].tx_id,add[i].index) else{assert false;return};assert exact(q,add[i])}
    assert index_apply(s,kaspa.utxostate.Diff{remove:[],add:[synthetic_row(9000,0,1)]}) is .Err(.Limit)
    let .Ok(reverted)=index_apply(next,kaspa.utxostate.Diff{remove:add.clone(),add:remove.clone()}) else{assert false;return}
    let a=index_rows(s);let b=index_rows(reverted)
    for i in 0..8192{assert exact(a[i],b[i])}
}''')
    manifest=dict(archive_sha256=sha,previous_audit_sha256=AUDIT_SHA,config=cfg,full_reconstruction=stats,
                  all_nonzero_count=len(nonzero),max_storage_mass=max_mass,first_single_output=first_one,selected_seeds=seeds,
                  actual_children=steps,original_signature_diagnostics={i:own[i]for i in DIAG})
    for n,s in [('archive_roster.blood','\n'.join(roster)+'\n'),('public_diagnostic_tests.blood','\n'.join(vm)+'\n'),('native-full-tests.blood.native','\n'.join(native)+'\n'),('source-receipt.json',json.dumps(x['conv'](manifest),indent=2)+'\n')]:save(n,s)
    for i,s in steps.items():print('child',i,'rows',s['row_count'],'root',s['root'].hex(),'fees',s['fees'],'masses',s['masses'],'accepted',s['accepted'],flush=True)
if __name__=='__main__':main()
