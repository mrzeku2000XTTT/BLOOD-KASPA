#!/usr/bin/env python3
"""Exact original public normalized-Go archive header/body and selected-path states.
Independent public signature, ID, mass and MuHash calculations. No private keys,
network, new transactions or fixture writes in prior packages."""
from pathlib import Path
import copy,gzip,hashlib,importlib.util,struct,sys,json,runpy
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
pub=load('public',HERE/'../script-signature-context/generate_vectors.py')
body=runpy.run_path(str(HERE/'../block-body-validation/generate.py'),run_name='body_oracle')
p=HERE/'../utxo-commitment/generate_fixtures.py'
scope={'__file__':str(p),'__name__':'read_only'}
exec(compile(p.read_text().split('rust=RUST.read_text()',1)[0],str(p),'exec'),scope)
import functools
scope['element']=functools.lru_cache(maxsize=None)(scope['element'])
root=scope['finalize'];assert root().hex()=='544eb3142c000f0ad2c76ac41f4222abbababed830eeafee4b6dc56b52d5cac0'
q=lambda n,w=8:int(n).to_bytes(w,'little')
he=bytes.fromhex
def hb(h):
    b=q(h['version'],2)+q(len(h['parentsByLevel']))
    for p in h['parentsByLevel']:b+=q(len(p))+b''.join(map(he,p))
    b+=b''.join(he(h[x])for x in ['hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'])
    b+=q(h['timestamp'])+q(h['bits'],4)+q(h['nonce'])+q(h['daaScore'])+q(h['blueScore'])
    work=he(h['blueWork']).lstrip(b'\x00')
    return b+q(len(work))+work+he(h['pruningPoint'])
def rb(r):
    return r['id']+struct.pack('<IQQBHQ',r['index'],r['daa'],r['value'],r['coinbase'],r['version'],len(r['script']))+r['script']
def rr(rows):return root([rb(r)for r in rows])
def tid(t):return body['txid'](t)
def full(t):return body['full'](t)
def txhash(t):return body['blake'](full(t),b'TransactionHash')
def ptr(r):return r['id'],r['index']
def outrows(t,score,cb,creator):
    return [dict(id=tid(t),index=i,value=o['value'],version=int.from_bytes(he(o['scriptPublicKey'])[:2],'little'),script=he(o['scriptPublicKey'])[2:],
                 daa=score,coinbase=cb,creator=creator)for i,o in enumerate(t['outputs'])]
def apply(rows,remove,add):
    keys={ptr(r)for r in remove};assert keys <= {ptr(r)for r in rows}
    a=[r for r in rows if ptr(r)not in keys]+add
    assert len({ptr(r)for r in a})==len(a);return a
def verify(t,rows,pov,creator,ordinal):
    assert t['version']==0 and len(t['inputs'])==1 and t['lockTime']==0 and t['subnetworkId']==bytes(20).hex() and t['gas']==0 and t['payload']=='' and t['storageMass']==0
    i=t['inputs'][0];assert i['sigOpCount']==1 and i['computeBudget']==0 and i['sequence']==0
    op=i['previousOutpoint'];key=he(op['transactionId']),op['index']
    found=[r for r in rows if ptr(r)==key];assert len(found)==1
    old=found[0];assert not old['coinbase'] or pov-old['daa']>=200
    assert pov>=old['daa'];assert old['version']==0 and len(old['script'])==34 and old['script'][0]==32 and old['script'][-1]==0xac
    outs=[(o['value'],he(o['scriptPublicKey'])[2:]) for o in t['outputs']]
    assert all(he(o['scriptPublicKey'])[:2]==b'\x00\x00' and o['covenant'] is None for o in t['outputs'])
    w=he(i['signatureScript']);assert w[0]==65 and len(w)==66
    synthetic_named=dict(id=old['id'],index=old['index'],value=old['value'],script=old['script'],sequence=i['sequence'],out=outs,lock=t['lockTime'])
    digest=pub.digest(synthetic_named,w[-1]);assert pub.oracle.verify('schnorr',old['script'][1:-1],digest,w[1:-1])=='Valid'
    p=lambda s:(63+len(s)+99)//100
    assert p(old['script'])==1
    storage=max(0,sum(10000*p(s)**2//v for v,s in outs)-10000//old['value']);assert storage==t['storageMass']
    fee=old['value']-sum(v for v,s in outs);assert fee>=0
    compute,transient,_=body['mass'](t)
    return dict(row=creator,ordinal=ordinal,id=tid(t),full_hash=txhash(t),digest=digest,spent=old,fee=fee,storage=storage,compute=compute,transient=transient,
                add=outrows(t,pov,False,creator))
def arr(b):return '['+','.join(map(str,b))+']'
def hx(b):return f'hex_bytes("{b.hex()}")'
def block_code(r,i):
    return f'ArchiveBlock{{row:{i},header:{hx(hb(r["header"]))},body:[{",".join(hx(full(t))for t in r["transactions"])}]}}'
def groups_code(rows):
    groups=[]
    for r in rows:
        assert r['coinbase'] and r['version']==0 and r['value']==44000000000
        if not groups or groups[-1]['id']!=r['id']:groups.append(dict(id=r['id'],score=r['daa'],count=0,script=r['script']))
        g=groups[-1];assert g['score']==r['daa'] and g['count']==r['index'] and g['script']==r['script'];g['count']+=1
    assert len({r['script']for r in rows})==1
    return f'group_rows([{",".join(f"Group{{id:{arr(g['id'])},score:{g['score']},count:{g['count']}}}"for g in groups)}],{hx(groups[0]["script"])})'
def direct_code(r):
    return f'kaspa.utxostate.Record{{tx_id:{hx(r["id"])},index:{r["index"]},amount:{r["value"]}u64,script_version:{r["version"]},script:{hx(r["script"])},daa_score:{r["daa"]}u64,coinbase:{str(r["coinbase"]).lower()},covenant_id:.None}}'
def diagnostic(c,blockfun,a,pov):
    return f'''test "{c} original source row {a["row"]} ordinal {a["ordinal"]} signature diagnostic only" {{
    // The exact spent record is independently extracted from the real
    // root-correlated archive. This private single-record diagnostic
    // does NOT authenticate a complete state or return an acceptance proof.
    let .Ok(b)=check(.{c},{blockfun}()) else{{assert false;return}}
    let .Ok(s)=kaspa.utxostate.from_rows([{direct_code(a["spent"])}]) else{{assert false;return}}
    let .Ok(r)=verify(.{c},b,{a["ordinal"]},s,{pov}) else{{assert false;return}}
    assert r.digest=={hx(a["digest"])} && r.id=={arr(a["id"])} && r.full_hash=={arr(a["full_hash"])}
    assert r.fee=={a["fee"]} && r.storage=={a["storage"]} && r.compute=={a["compute"]} && r.transient=={a["transient"]}
    assert r.spent.daa_score=={a["spent"]["daa"]} && r.spent.coinbase=={str(a["spent"]["coinbase"]).lower()}
}}'''
def proof_test(name,source,child,merged,rep,ownchild,fee,ms):
    lines=[f'let .Ok(selected)=replay_path(.{name},{source}_path()) else{{assert false;return}}',
           f'assert at(selected)=={rep[0]["row"]} && root(selected)=={hx(source_roots[source])}',
           f'let .Ok(p)=accept_child(selected,[{",".join(merged)}],{child}()) else{{assert false;return}}',
           f'assert accepted_count(p)=={len(rep)} && fees(p)=={fee} && masses(p)=={arr(ms)}',
           f'let b=child_bound(p);assert root(b)=={hx(child_roots[child])} && kaspa.utxostate.count(state(b))=={child_counts[child]}']
    for i,r in enumerate(rep):
        lines+= [f'let .Some(s{i})=accepted_spend(p,{i}) else{{assert false;return}}',
                f'assert s{i}.row=={r["row"]} && s{i}.ordinal=={r["ordinal"]} && s{i}.id=={arr(r["id"])} && s{i}.digest=={hx(r["digest"])} && s{i}.fee=={r["fee"]} && s{i}.spent.daa_score=={r["spent"]["daa"]}']
    lines += [f'let .Ok(own)=verify_own_all(b) else{{assert false;return}};assert own.len()=={len(ownchild)}']
    for i,r in enumerate(ownchild):
        lines += [f'assert own[{i}].spent.tx_id=={hx(r["spent"]["id"])} && own[{i}].spent.index=={r["spent"]["index"]} && own[{i}].spent.daa_score=={r["spent"]["daa"]} && own[{i}].spent.coinbase=={str(r["spent"]["coinbase"]).lower()} && own[{i}].digest=={hx(r["digest"])} && own[{i}].fee=={r["fee"]}']
    return f'test "native {("custom" if name=="Custom450" else "goref")} complete path and child acceptance" {{\n    '+'\n    '.join(lines)+'\n}'
source_roots={};child_roots={};child_counts={}
def main():
    expected={
      'testing/integration/src/consensus_integration_tests.rs':'e285030fa4a016de54ad62dbd2b93f3482e4ad3f459319898bc8d0aafd4bcab4',
      'consensus/core/src/config/params.rs':'dde48b628f602de112eb999285901257347f74f7c3811caa8e8eb016e2ded233',
      'consensus/src/pipeline/virtual_processor/utxo_validation.rs':'dc018541a13ddf7f06eaae96d6f427eff57d3ab63302cfab3fc5bbbcd8bcd2a0',
      'consensus/src/processes/transaction_validator/tx_validation_in_utxo_context.rs':'8e6f22b0f0280df9c3baad39654e3ce15c0b25cc5a97b720add1bbdc721e6786'}
    for k,v in expected.items():assert hashlib.sha256((ROOT/k).read_bytes()).hexdigest()==v
    # Exact archived source config and actual first ordinary targets; child
    # 210 source208 plus 207 and209, child214 source212 plus211.
    cases=[('Goref1060','goref-1060-tx-265-blocks','f372adb0ff1869fcd11f458ca1a034fe7f76c5d2ca9f0b699ae43e43307b1055',[207,208],208,210,[207,209]),
          ('Custom450','goref_custom_pruning_depth','b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970',[212],212,214,[211])]
    roster=['namespace kaspa.historical_tx','// Exact immutable archive row identities and selected paths.']
    vm=['namespace kaspa.historical_tx','// Genuine archive headers, canonical bodies and independently reconstructed rooted prestate rows.']
    native=['namespace kaspa.historical_tx','// Actual selected-parent paths reconstructed in Blood, native full source/child proofs.']
    hashes={};paths={};merges={};report={}
    for corpus,name,sha,targets,selected,child,merge in cases:
        p=ROOT/'testing/integration/testdata/dags_for_json_tests'/name/'blocks.json.gz'
        assert hashlib.sha256(p.read_bytes()).hexdigest()==sha
        with gzip.open(p,'rt')as f:
            config=json.loads(next(f));data=[json.loads(next(f))for _ in range(child+1)]
        assert config['crescendo_activation']==0 and config['storage_mass_parameter']==10000 and config['blockrate']['coinbase_maturity']==200 and config['mass_per_tx_byte']==1 and config['mass_per_script_pub_key_byte']==10 and config['mass_per_sig_op']==1000
        assert config['skip_proof_of_work'] and config['blockrate']['target_time_per_block']==1000
        ids={r['header']['hash']:i for i,r in enumerate(data)}
        assert len(ids)==len(data)
        for r in data:
            h=r['header'];assert body['blake'](hb(h),b'BlockHash').hex()==h['hash']
            assert body['merkle']([txhash(t)for t in r['transactions']]).hex()==h['hashMerkleRoot']
        past=[{0}]
        for i,r in enumerate(data[1:],1):
            ps=[ids[x]for x in r['header']['parentsByLevel'][0]]
            assert max(ps,key=lambda a:(int(data[a]['header']['blueWork'],16),data[a]['header']['hash']))==ps[0]
            past.append({i}.union(*(past[k]for k in ps)))
        # Exact historical child roster (source selected + ordered strict
        # past difference); known complete prefix from authentic archive.
        assert ids[data[child]['header']['parentsByLevel'][0][0]]==selected
        assert sorted(past[child]-past[selected]-{child},key=lambda a:(int(data[a]['header']['blueWork'],16),data[a]['header']['hash']))==merge
        required=set(targets+[child]+merge);pathmap={}
        rpaths={}
        rec={'archive_sha256':sha,'config':config,'source_sha256':expected,'targets':{}}
        for row in targets:
            path=[row]
            while path[-1]!=0:path.append(ids[data[path[-1]]['header']['parentsByLevel'][0][0]])
            path=path[::-1];required.update(path);pathmap[row]=path
            rows=[];rframes=[]
            assert rr(rows).hex()==data[0]['header']['utxoCommitment']
            for parent,n in zip(path,path[1:]):
                assert len(data[parent]['transactions'])==1
                rows=apply(rows,[],outrows(data[parent]['transactions'][0],data[n]['header']['daaScore'],True,parent))
                assert rr(rows).hex()==data[n]['header']['utxoCommitment'],(name,n)
                rframes.append(dict(row=n,root=rr(rows).hex(),count=len(rows)))
            assert len(rows)<=256
            rpaths[row]=rows
            source_name=f'{corpus.lower()}_{row}'
            source_roots[source_name]=rr(rows)
            vm.append(f'fn {source_name}_block()->ArchiveBlock{{{block_code(data[row],row)}}}')
            vm.append(f'fn {source_name}_rows()->Vec<kaspa.utxostate.Record>{{{groups_code(rows)}}}')
            own=[verify(t,rows,data[row]['header']['daaScore'],row,i)for i,t in enumerate(data[row]['transactions'][1:],1)]
            for a in own:
                vm.append(diagnostic(corpus,source_name+'_block',a,data[row]['header']['daaScore']))
                native.append(f'''test "{corpus} actual row{row} input {a["ordinal"]} from authenticated prestate" {{
    let .Ok(b)=bind_source(.{corpus},{source_name}_block(),{source_name}_rows()) else{{assert false;return}}
    assert kaspa.utxostate.count(state(b))=={len(rows)}
    let .Ok(r)=verify_own_input(b,{a["ordinal"]}) else{{assert false;return}}
    assert r.id=={arr(a["id"])} && r.full_hash=={arr(a["full_hash"])} && r.digest=={hx(a["digest"])}
    assert r.spent.tx_id=={hx(a["spent"]["id"])} && r.spent.index=={a["spent"]["index"]} && r.spent.amount=={a["spent"]["value"]}u64 && r.spent.daa_score=={a["spent"]["daa"]} && r.spent.coinbase
    assert r.fee=={a["fee"]} && r.storage=={a["storage"]} && r.compute=={a["compute"]} && r.transient=={a["transient"]} && r.used_script_units==100001 && r.allowed_script_units==109999
}}''')
            rec['targets'][row]=dict(path=path,rows=len(rows),root=rr(rows),frames=rframes,own=own)
        selected_rows=rpaths[selected]
        score=data[child]['header']['daaScore']
        current=apply(selected_rows,[],outrows(data[selected]['transactions'][0],score,True,selected))
        accepted=[]
        for k in [selected]+merge:
            for ordinal,t in enumerate(data[k]['transactions'][1:],1):
                a=verify(t,current,score,k,ordinal);accepted.append(a);current=apply(current,[a['spent']],a['add'])
        assert rr(current).hex()==data[child]['header']['utxoCommitment'],(name,child,rr(current).hex())
        ownchild=[verify(t,current,score,child,i)for i,t in enumerate(data[child]['transactions'][1:],1)]
        cname=f'{corpus.lower()}_{child}_block'
        child_roots[cname]=rr(current);child_counts[cname]=len(current)
        vm.append(f'fn {cname}()->ArchiveBlock{{{block_code(data[child],child)}}}')
        for row in merge:
            if row not in targets:vm.append(f'fn {corpus.lower()}_{row}_block()->ArchiveBlock{{{block_code(data[row],row)}}}')
        # Native selected path code uses core fixture's terminal block
        # and exact original ancestors (no guessed or synthesized rows).
        path=pathmap[selected];sources=[]
        for i in path[:-1]:
            f=f'{corpus.lower()}_native_{i}'
            native.append(f'fn {f}()->ArchiveBlock{{{block_code(data[i],i)}}}');sources.append(f+'()')
        source_name=f'{corpus.lower()}_{selected}'
        sources.append(source_name+'_block()')
        native.append(f'fn {source_name}_path()->Vec<ArchiveBlock>{{[{",".join(sources)}]}}')
        ms=[sum(a[k]for a in accepted)for k in ['storage','compute','transient']]
        native.append(proof_test(corpus,source_name,cname,[f'{corpus.lower()}_{m}_block()'for m in merge],accepted,ownchild,sum(a['fee']for a in accepted),ms))
        # VM direct target child rooted witness built from actual accepted rows;
        # key detail: two Goref child inputs spend previous ordinary outputs.
        # Use full exact row list for native path; expose individual positive in
        # core by deriving child rows through actual child header root witness.
        # This witness is not caller-invented, its root and independent actual
        # signatures were checked above. Compact common coinbase prefix plus
        # exact ordinary outputs.
        cb=[r for r in current if r['coinbase']]
        # Remaining rows can have gaps in consumed creator's output indices.
        # Emit exact lightweight points for all child rows via direct row list.
        vm.append(f'fn {corpus.lower()}_{child}_rows()->Vec<kaspa.utxostate.Record>{{[{",".join(map(direct_code,current))}]}}')
        for a in ownchild:
            if not a['spent']['coinbase'] or corpus=='Custom450':
                vm.append(diagnostic(corpus,cname,a,score))
                native.append(f'''test "{corpus} actual child row{child} previously accepted dependency {a["ordinal"]}" {{
    let .Ok(b)=bind_source(.{corpus},{cname}(),{corpus.lower()}_{child}_rows()) else{{assert false;return}}
    let .Ok(v)=verify_own_input(b,{a["ordinal"]}) else{{assert false;return}}
    assert v.digest=={hx(a["digest"])} && v.spent.coinbase=={str(a["spent"]["coinbase"]).lower()} && v.spent.daa_score=={a["spent"]["daa"]} && v.spent.tx_id=={hx(a["spent"]["id"])} && v.spent.index=={a["spent"]["index"]}
}}''')
        hashes[corpus]={i:he(data[i]['header']['hash'])for i in sorted(required)}
        paths[corpus]=pathmap;merges[corpus]=(selected,child,merge)
        rec['child']=dict(row=child,selected=selected,merge=merge,root=rr(current),count=len(current),accepted=accepted,own=ownchild,fees=sum(a['fee']for a in accepted),masses=ms)
        report[corpus]=rec
        print(corpus,'first source roots',[(i,rr(rpaths[i]).hex(),len(rpaths[i]))for i in targets],'child',child,rr(current).hex(),len(current),'accepted ordinary',len(accepted),'child own',len(ownchild))
    s=['fn expected_hash(c:Corpus,row:u64)->Option<[u8;32]>{']
    for c,d in hashes.items():
        s += [f'    if c==Corpus.{c}{{',*[f'        if row=={i}{{return .Some({arr(h)})}}'for i,h in d.items()],'    }']
    s+=['    .None','}'];roster+=s
    s=['fn expected_path(c:Corpus,row:u64)->Option<Vec<u64>>{']
    for c,d in paths.items():
        for i,path in d.items():s.append(f'    if c==Corpus.{c}&&row=={i}{{return .Some({arr(path)})}}')
    s+=['    .None','}'];roster+=s
    s=['fn expected_merges(c:Corpus,selected:u64,child:u64)->Option<Vec<u64>>{']
    for c,(a,b,m)in merges.items():s.append(f'    if c==Corpus.{c}&&selected=={a}&&child=={b}{{return .Some({arr(m)})}}')
    s+=['    .None','}'];roster+=s
    def conv(x):
        if isinstance(x,bytes):return x.hex()
        if isinstance(x,list):return [conv(i)for i in x]
        if isinstance(x,dict):return {k:conv(v)for k,v in x.items()}
        return x
    for path,val in [('archive_roster.blood','\n'.join(roster)+'\n'),('public_source_tests.blood','\n\n'.join(vm)+'\n'),('native-full-tests.blood.native','\n\n'.join(native)+'\n'),('source-receipt.json',json.dumps(conv(report),indent=2)+'\n')]:
        p=HERE/path
        if '--check' in sys.argv:assert p.read_text()==val,path
        else:p.write_text(val)
        print(path,hashlib.sha256(val.encode()).hexdigest())
if __name__=='__main__':main()
