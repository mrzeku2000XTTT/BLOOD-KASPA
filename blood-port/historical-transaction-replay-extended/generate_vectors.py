#!/usr/bin/env python3
"""Independent later actual archive replay with immutable per-source batches."""
from pathlib import Path
import runpy,gzip,json,hashlib,sys,copy
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
old=runpy.run_path(str(HERE/'../historical-transaction-acceptance/generate_vectors.py'),run_name='prior_oracle')
body=old['body'];hb=old['hb'];full=old['full'];tid=old['tid'];txhash=old['txhash'];rr=old['rr'];rb=old['rb'];ptr=old['ptr'];outrows=old['outrows'];apply=old['apply'];verify=old['verify'];arr=old['arr'];hx=old['hx'];block_code=old['block_code'];direct_code=old['direct_code'];he=bytes.fromhex
def litvec(xs):return '['+','.join(map(str,xs))+']'
def byteslist(rows):return '['+','.join(map(direct_code,rows))+']'
def conv(x):
    if isinstance(x,bytes):return x.hex()
    if isinstance(x,list):return [conv(i)for i in x]
    if isinstance(x,dict):return {k:conv(v)for k,v in x.items()}
    return x
def plusm(rs):
    return [sum(r[k]for r in rs)for k in ['storage','compute','transient']]
def main():
    conf_context=json.load(open(HERE/'../archive-context-windows/source-receipt.json'))
    assert conf_context['source_sha256']=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
    frames=conf_context['frames']
    cases=[('Custom450','goref_custom_pruning_depth','b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970',[211,212],213,221),
           ('Goref1060','goref-1060-tx-265-blocks','f372adb0ff1869fcd11f458ca1a034fe7f76c5d2ca9f0b699ae43e43307b1055',[210],211,220)]
    native=['namespace kaspa.historical_extended','// Native exact authenticated later state replay across real branched archive sources.']
    core=['namespace kaspa.historical_extended','// Actual public diagnostic source blocks, non-acceptance VM fixtures.']
    roster=['namespace kaspa.historical_extended']
    hashes={};orders={};manifest={}
    for corpus,name,sha,seeds,start,end in cases:
        p=ROOT/'testing/integration/testdata/dags_for_json_tests'/name/'blocks.json.gz'
        assert hashlib.sha256(p.read_bytes()).hexdigest()==sha
        with gzip.open(p,'rt')as f:
            cfg=json.loads(next(f));blocks=[json.loads(next(f))for _ in range(end+1)]
        assert cfg['crescendo_activation']==0 and cfg['storage_mass_parameter']==10000 and cfg['blockrate']['coinbase_maturity']==200
        ids={b['header']['hash']:i for i,b in enumerate(blocks)}
        past=[{0}];states=[[]];steps={};selected_roster={}
        for i,b in enumerate(blocks):
            h=b['header']
            assert body['blake'](hb(h),b'BlockHash').hex()==h['hash']
            assert body['merkle']([txhash(t)for t in b['transactions']]).hex()==h['hashMerkleRoot']
            if i==0:assert rr([]).hex()==h['utxoCommitment'];continue
            ps=[ids[x]for x in h['parentsByLevel'][0]]
            sp=max(ps,key=lambda j:(int(blocks[j]['header']['blueWork'],16),blocks[j]['header']['hash']));assert sp==ps[0]
            past.append({i}.union(*(past[j]for j in ps)))
            merges=[sp]+sorted(past[i]-past[sp]-{i},key=lambda j:(int(blocks[j]['header']['blueWork'],16),blocks[j]['header']['hash']))
            selected_roster[i]=merges
            if corpus=='Custom450':
                f=frames[i-1];assert f['id']==h['hash'] and f['declared_utxo_root']==h['utxoCommitment']
                assert f['window']['selected']==sp and f['window']['ordered_mergeset']==merges and f['window']['daa_score']==h['daaScore']
            pov=h['daaScore'];cb=outrows(blocks[sp]['transactions'][0],pov,True,sp)
            state=apply(states[sp],[],cb);sr=[]
            for source in merges:
                accepted=[];declined=[];oldview=state;remove=[];add=[]
                keys={ptr(r):r for r in oldview}
                for j,t in enumerate(blocks[source]['transactions'][1:],1):
                    ins=[(he(x['previousOutpoint']['transactionId']),x['previousOutpoint']['index'])for x in t['inputs']]
                    reason=None
                    if any(k not in keys for k in ins):reason='MissingOutpoint'
                    elif any(keys[k]['coinbase'] and pov-keys[k]['daa']<200 for k in ins):reason='Immature'
                    if reason:
                        assert source!=sp
                        declined.append(dict(row=source,ordinal=j,id=tid(t),full_hash=txhash(t),reason=reason))
                        continue
                    a=verify(t,oldview,pov,source,j);accepted.append(a);remove.append(a['spent']);add+=a['add']
                state=apply(state,remove,add)
                sr.append(dict(row=source,id=he(blocks[source]['header']['hash']),accepted=accepted,declined=declined,fees=sum(a['fee']for a in accepted),masses=plusm(accepted)))
            assert rr(state).hex()==h['utxoCommitment'],(corpus,i)
            own=[verify(t,state,pov,i,j)for j,t in enumerate(b['transactions'][1:],1)]
            states.append(state)
            if i>=start:
                flat=[a for s in sr for a in s['accepted']]
                steps[i]=dict(row=i,selected=sp,merges=merges,pov=pov,header=he(h['hash']),root=rr(state),row_count=len(state),rows=state,coinbase_add=cb,
                              sources=sr,own=own,accepted=len(flat),declined=sum(len(s['declined'])for s in sr),fees=sum(a['fee']for a in flat),masses=plusm(flat))
        required=set(seeds)
        for i,r in steps.items():required.add(i);required.update(r['merges'])
        hashes[corpus]={i:he(blocks[i]['header']['hash'])for i in sorted(required)}
        orders[corpus]={i:steps[i]['merges']for i in steps}
        label=corpus.lower()
        # All actual later bodies used by native generator are public exact
        # fixtures; VM uses a few later source blocks for cheap diagnostics.
        vm_rows=[start,end]
        if corpus=='Goref1060':vm_rows=[211,216,220]
        for i in sorted(required):
            text=f'fn {label}_block_{i}()->ArchiveBlock{{{block_code(blocks[i],i)}}}'
            (core if i in vm_rows else native).append(text)
        for i in seeds:
            native.append(f'fn {label}_seed_{i}()->Vec<kaspa.utxostate.Record>{{{byteslist(states[i])}}}')
        # Actual later child-row own digest diagnostics, independent actual
        # previous output and exact source body, no rooted-state claims.
        for i in vm_rows:
            if not steps[i]['own']:continue
            a=steps[i]['own'][0];r=a['spent']
            core.append(f'''test "{corpus} actual later row {i} original signature diagnostic only" {{
    let .Ok(b)=check(.{corpus},{label}_block_{i}()) else{{assert false;return}}
    let .Ok(s)=kaspa.utxostate.from_rows([{direct_code(r)}]) else{{assert false;return}}
    let .Ok(v)=verify(.{corpus},b,{a["ordinal"]},s,{steps[i]["pov"]}) else{{assert false;return}}
    assert v.id=={arr(a["id"])} && v.full_hash=={arr(a["full_hash"])}
    assert v.inputs.len()==1 && v.inputs[0].spent.daa_score=={r["daa"]} && v.inputs[0].spent.coinbase=={str(r["coinbase"]).lower()} && v.inputs[0].digest=={hx(a["digest"])}
    assert v.fee=={a["fee"]} && v.storage=={a["storage"]} && v.compute=={a["compute"]} && v.transient=={a["transient"]}
}}''')
        # Synthetic multi-input negative formed ONLY from two actual old
        # source witnesses: no new signing, no rooted acceptance claim.
        # Independently recompute common v0 ALL hash and confirm old signature fails.
        if corpus=='Goref1060':
            i=211;a,b=steps[i]['own'][:2]
            t=blocks[i]['transactions'][1]
            rows2=[a['spent'],b['spent']]
            q=lambda n,w=8:int(n).to_bytes(w,'little')
            h=lambda x:hashlib.blake2b(x,key=b'TransactionSigningHash',digest_size=32).digest()
            sp=lambda r:q(r['version'],2)+q(len(r['script']))+r['script']
            op=lambda r:r['id']+q(r['index'],4)
            outpre=b''.join(q(o['value'])+he(o['scriptPublicKey'])[:2]+q(len(he(o['scriptPublicKey'])[2:]))+he(o['scriptPublicKey'])[2:] for o in t['outputs'])
            pre=q(0,2)+h(b''.join(op(r)for r in rows2))+h(bytes(16))+h(b'\x01\x01')+op(rows2[0])+sp(rows2[0])+q(rows2[0]['value'])+q(0)+b'\x01'+h(outpre)+q(0)+bytes(20)+q(0)+bytes(32)+b'\x01'
            digest=h(pre);sig=he(t['inputs'][0]['signatureScript'])
            assert sig[-1]==1 and old['pub'].oracle.verify('schnorr',rows2[0]['script'][1:-1],digest,sig[1:-1])=='Invalid'
            core.append(f'''test "synthetic unsigned two-input mutation rejects original archived signature" {{
    let .Ok(b)=check(.Goref1060,goref1060_block_211()) else{{assert false;return}}
    let extra=b.txs[2].inputs[0].clone()
    b.txs[1].inputs.push(move extra)
    let .Ok(s)=kaspa.utxostate.from_rows([{direct_code(rows2[0])},{direct_code(rows2[1])}]) else{{assert false;return}}
    assert verify(.Goref1060,b,1,s,{steps[i]["pov"]}) is .Err(.InvalidSignature(211,1,0))
}}''')
            core.append(f'''test "independent shared two-input public sighash mutation digest" {{
    let .Ok(b)=check(.Goref1060,goref1060_block_211()) else{{assert false;return}}
    let t=b.txs[1]
    let d=kaspa.script_crypto.DigestTx{{version:0,inputs:[
        kaspa.script_crypto.PopulatedInput{{txid:{arr(rows2[0]["id"])},index:{rows2[0]["index"]},sequence:0,commit:.Sigops(1),utxo_value:{rows2[0]["value"]}u64,utxo_script_version:0,utxo_script:{hx(rows2[0]["script"])}}},
        kaspa.script_crypto.PopulatedInput{{txid:{arr(rows2[1]["id"])},index:{rows2[1]["index"]},sequence:0,commit:.Sigops(1),utxo_value:{rows2[1]["value"]}u64,utxo_script_version:0,utxo_script:{hx(rows2[1]["script"])}}}],
        outputs:[kaspa.script_crypto.Output{{value:t.outputs[0].value,script_version:0,script:t.outputs[0].script.clone(),covenant:.None}},
                 kaspa.script_crypto.Output{{value:t.outputs[1].value,script_version:0,script:t.outputs[1].script.clone(),covenant:.None}}],
        lock_time:0,subnet:[0u8;20],gas:0,payload:[]}}
    let .Ok(z)=kaspa.script_crypto.schnorr_digest(d,0,1) else{{assert false;return}}
    assert z=={hx(digest)}
}}''')
        # Test definite decline in a deliberately incomplete diagnostic view,
        # NOT claimed to be an actual rooted state or historical decline.
        i=vm_rows[0];source=steps[i]
        if source['own']:
            core.append(f'''test "{corpus} incomplete diagnostic view records actual missing-input reason and selected fails" {{
    let .Ok(b)=check(.{corpus},{label}_block_{i}()) else{{assert false;return}}
    let .Ok(s)=kaspa.utxostate.from_rows([]) else{{assert false;return}}
    let .Ok(r)=source_batch(.{corpus},b,s,{source["pov"]},false) else{{assert false;return}}
    assert r.accepted.len()==0 && r.declined.len()=={len(source["own"])} && r.fees==0
    for d in r.declined{{assert d.reason==DeclineReason.MissingOutpoint}}
    assert source_batch(.{corpus},b,s,{source["pov"]},true) is .Err(.SelectedDeclined({i},1))
}}''')
        # Verify every branch step using only prior sealed state indexed by row.
        # All own child signatures checked by accept_child; all ordered source
        # accepted/declined identities, fees, masses, CB accepted outputs
        # and exact child root/row cardinality matched to independent oracle.
        lines=[]
        for j,i in enumerate(seeds):
            lines.append(f'let .Ok(seed{j})=bind_source(.{corpus},{label}_block_{i}(),{label}_seed_{i}()) else{{assert false;return}}')
        lines.append('let states:Vec<Bound>=['+','.join(f'seed{j}.clone()'for j in range(len(seeds)))+']')
        origin=seeds[0]
        for i,r in steps.items():
            # row indices contiguous from seed minimum.
            assert i-origin==len(seeds)+i-start
            others=','.join(f'{label}_block_{m}()'for m in r['merges'][1:])
            lines += [f'let .Ok(p{i})=accept_child(states[{r["selected"]-origin}],[{others}],{label}_block_{i}()) else{{assert false;return}}',
               f'assert fees(p{i})=={r["fees"]} && masses(p{i})=={litvec(r["masses"])} && accepted_count(p{i})=={r["accepted"]} && declined_count(p{i})=={r["declined"]}',
               f'let b{i}=child_bound(p{i});assert at(b{i})=={i} && root(b{i})=={hx(r["root"])} && kaspa.utxostate.count(state(b{i}))=={r["row_count"]}',
               f'let cb{i}=coinbase_diff(p{i});assert cb{i}.remove.len()==0 && cb{i}.add.len()=={len(r["coinbase_add"])}',
               f'for cb in cb{i}.add{{assert cb.coinbase && cb.daa_score=={r["pov"]}}}',
               f'assert source_count(p{i})=={len(r["sources"])}']
            for k,sr in enumerate(r['sources']):
                x=f's{i}_{k}'
                lines += [f'let .Some({x})=source_receipt(p{i},{k}) else{{assert false;return}}',
                          f'assert {x}.row=={sr["row"]} && {x}.id=={arr(sr["id"])} && {x}.fees=={sr["fees"]} && {x}.accepted.len()=={len(sr["accepted"])} && {x}.declined.len()=={len(sr["declined"])}']
                for j,a in enumerate(sr['accepted']):
                    y=f'{x}.accepted[{j}]'
                    lines += [f'assert {y}.id=={arr(a["id"])} && {y}.full_hash=={arr(a["full_hash"])} && {y}.ordinal=={a["ordinal"]} && {y}.fee=={a["fee"]} && {y}.inputs[0].digest=={hx(a["digest"])}',
                              f'assert {y}.inputs[0].spent.tx_id=={hx(a["spent"]["id"])} && {y}.inputs[0].spent.index=={a["spent"]["index"]} && {y}.inputs[0].spent.daa_score=={a["spent"]["daa"]}']
            lines += [f'let o{i}=own_spends(p{i});assert o{i}.len()=={len(r["own"])}']
            for j,a in enumerate(r['own']):
                lines.append(f'assert o{i}[{j}].id=={arr(a["id"])} && o{i}[{j}].inputs[0].digest=={hx(a["digest"])} && o{i}[{j}].inputs[0].spent.daa_score=={a["spent"]["daa"]}')
            lines.append(f'states.push(b{i}.clone())')
        testname='native custom actual later source roster through row221' if corpus=='Custom450' else 'native goref actual later source roster through row220'
        native.append(f'test "{testname}" {{\n    '+'\n    '.join(lines)+'\n}')
        # Representative rooted rejection with authentic source block but
        # no prestate witness. Tests the public binding gate, not the
        # private diagnostic decline.
        core.append(f'''test "{corpus} actual later source cannot bind an empty prestate" {{
    assert bind_source(.{corpus},{label}_block_{vm_rows[0]}(),[]) is .Err(.RootMismatch({vm_rows[0]}))
}}''')
        manifest[corpus]=dict(archive_sha256=sha,config=cfg,start=start,end=end,seeds={i:dict(root=rr(states[i]),rows=states[i])for i in seeds},steps=steps)
        print(corpus,'steps',len(steps),'all actual original roots and signatures matched independently; accepted',sum(r['accepted']for r in steps.values()),'declined',sum(r['declined']for r in steps.values()),'own',sum(len(r['own'])for r in steps.values()))
    roster+=['fn expected_hash(c:Corpus,row:u64)->Option<[u8;32]>{']
    for c,d in hashes.items():
        roster.append(f'    if c==Corpus.{c}{{')
        for i,h in d.items():roster.append(f'        if row=={i}{{return .Some({arr(h)})}}')
        roster.append('    }')
    roster+=['    .None','}','fn expected_merges(c:Corpus,selected:u64,child:u64)->Option<Vec<u64>>{']
    for c,d in orders.items():
        for i,m in d.items():roster.append(f'    if c==Corpus.{c}&&selected=={m[0]}&&child=={i}{{return .Some({arr(m[1:])})}}')
    roster+=['    .None','}']
    outputs=[('archive_roster.blood','\n'.join(roster)+'\n'),('public_diagnostic_tests.blood','\n\n'.join(core)+'\n'),('native-full-tests.blood.native','\n\n'.join(native)+'\n'),('source-receipt.json',json.dumps(conv(manifest),indent=2)+'\n')]
    for name,data in outputs:
        p=HERE/name
        if '--check' in sys.argv:assert p.read_text()==data,name
        else:p.write_text(data)
        print(name,hashlib.sha256(data.encode()).hexdigest())
if __name__=='__main__':main()
