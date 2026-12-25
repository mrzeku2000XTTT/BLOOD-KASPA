#!/usr/bin/env python3
"""Exact public archive scan and independently root-correlated later replay.
No private data, new signing, networking, or changes to preceding modules.
"""
from pathlib import Path
import runpy,gzip,json,hashlib,sys,collections,functools
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
old=runpy.run_path(str(HERE/'../historical-transaction-acceptance/generate_vectors.py'),run_name='prior_oracle')
body=old['body'];hb=old['hb'];full=old['full'];tid=old['tid'];txhash=old['txhash'];rr=old['rr'];rb=old['rb'];ptr=old['ptr'];outrows=old['outrows'];verify=old['verify'];arr=old['arr'];hx=old['hx'];block_code=old['block_code'];direct_code=old['direct_code'];he=bytes.fromhex
p=HERE/'../utxo-commitment/generate_fixtures.py'
scope={'__file__':str(p),'__name__':'read_only'}
exec(compile(p.read_text().split('rust=RUST.read_text()',1)[0],str(p),'exec'),scope)
P=scope['P'];element=functools.lru_cache(maxsize=None)(scope['element'])
inverse=functools.lru_cache(maxsize=None)(lambda pre:pow(element(pre),-1,P))
root_of=lambda value:scope['digest'](b'MuHashFinalize',value.to_bytes(384,'little'))
def litvec(xs):return '['+','.join(map(str,xs))+']'
def conv(x):
    if isinstance(x,bytes):return x.hex()
    if isinstance(x,list):return [conv(i)for i in x]
    if isinstance(x,dict):return {k:conv(v)for k,v in x.items()}
    return x
def plusm(rs):return [sum(r[k]for r in rs)for k in ['storage','compute','transient']]
CASES=[('Custom450','goref_custom_pruning_depth','b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970',222,320,20),
       ('Goref1060','goref-1060-tx-265-blocks','f372adb0ff1869fcd11f458ca1a034fe7f76c5d2ca9f0b699ae43e43307b1055',221,265,15),
       ('GorefNoTx','goref-notx-5000-blocks','6447382735fc5b4f7f1e7d54f67a3c63e76935694a3ecab32b60937a52447077',1,0,0)]
def load(name,sha):
    p=ROOT/'testing/integration/testdata/dags_for_json_tests'/name/'blocks.json.gz'
    calculated=hashlib.sha256(p.read_bytes()).hexdigest()
    if sha is not None:assert calculated==sha
    with gzip.open(p,'rt')as f:
        cfg=json.loads(next(f));blocks=[json.loads(l)for l in f]
    assert cfg['crescendo_activation']==0 and cfg['storage_mass_parameter']==10000 and cfg['blockrate']['coinbase_maturity']==200
    return cfg,blocks,calculated
def scan(cfg,blocks,sha):
    counts=collections.Counter();outpoints=collections.Counter();tot=0
    for row,b in enumerate(blocks):
        for j,t in enumerate(b['transactions'][1:],1):
            tot+=1;counts[len(t['inputs'])]+=1
            for x in t['inputs']:outpoints[(x['previousOutpoint']['transactionId'],x['previousOutpoint']['index'])]+=1
    return dict(archive_sha256=sha,blocks=len(blocks),ordinary_source_transactions=tot,input_count_histogram=dict(sorted(counts.items())),
            repeated_spent_outpoints=sum(v>1 for v in outpoints.values()),duplicate_spend_occurrences=sum(max(0,v-1)for v in outpoints.values()),
            max_spend_occurrences=max(outpoints.values(),default=0),config=cfg)


def verify_archive(t,rows,pov,creator,ordinal):
    # Exact single-input normalized Go-reference v0 form. Unlike previous
    # early boundary oracle, explicitly supports real nonzero storage mass.
    assert t['version']==0 and len(t['inputs'])==1 and t['lockTime']==0
    assert t['subnetworkId']==bytes(20).hex() and t['gas']==0 and t['payload']==''
    i=t['inputs'][0];op=i['previousOutpoint']
    assert i['sigOpCount']==1 and i['computeBudget']==0 and i['sequence']==0
    key=he(op['transactionId']),op['index']
    found=[r for r in rows if ptr(r)==key];assert len(found)==1
    r=found[0];assert pov>=r['daa'] and (not r['coinbase'] or pov-r['daa']>=200)
    assert r['version']==0 and len(r['script'])==34 and r['script'][0]==32 and r['script'][-1]==0xac
    outs=[(o['value'],he(o['scriptPublicKey'])[2:])for o in t['outputs']]
    assert all(he(o['scriptPublicKey'])[:2]==bytes(2) and o['covenant'] is None for o in t['outputs'])
    w=he(i['signatureScript']);assert len(w)==66 and w[0]==65
    pre=dict(id=r['id'],index=r['index'],value=r['value'],script=r['script'],sequence=i['sequence'],out=outs,lock=t['lockTime'])
    digest=old['pub'].digest(pre,w[-1]);assert old['pub'].oracle.verify('schnorr',r['script'][1:-1],digest,w[1:-1])=='Valid'
    plurality=lambda script:(63+len(script)+99)//100
    assert plurality(r['script'])==1 and r['value']>0 and all(v>0 for v,_ in outs)
    storage=max(0,sum(10000*plurality(script)**2//v for v,script in outs)-10000//r['value'])
    assert storage==t['storageMass'],(creator,ordinal,storage,t['storageMass'])
    fee=r['value']-sum(v for v,_ in outs);assert fee>=0
    compute,transient,_=body['mass'](t)
    return dict(row=creator,ordinal=ordinal,id=tid(t),full_hash=txhash(t),digest=digest,spent=r,fee=fee,storage=storage,compute=compute,transient=transient,add=outrows(t,pov,False,creator))

def replay(corpus,blocks,end,start,capture,frames=None):
    # Topological selected-parent states retained only while future rows
    # reference them; strict ancestor sets represented as exact integer bitsets.
    # Independent incremental MuHash normalized every row; re-derive complete
    # witness commitment from scratch at all captured boundaries.
    blocks=blocks[:end+1]
    ids={b['header']['hash']:i for i,b in enumerate(blocks)}
    parents=[[]]+[[ids[x]for x in b['header']['parentsByLevel'][0]]for b in blocks[1:]]
    work=[(int(b['header']['blueWork'],16),b['header']['hash'])for b in blocks]
    selected=[None]+[max(ps,key=lambda j:work[j])for ps in parents[1:]]
    assert all(selected[i]==parents[i][0]for i in range(1,len(blocks)))
    remaining=collections.Counter(selected[1:]);live={0:({},1)}
    past=[1];state_rows={};steps={};order={};proof_cache={};accepts=declines=own_count=0;decline_examples=[];max_rows=0
    if 0 in capture:state_rows[0]=[]
    def bits(x):
        while x:
            y=x&-x;x-=y;yield y.bit_length()-1
    def modify(state,acc,remove,add):
        for r in remove:assert state.pop(ptr(r))==r;acc=acc*inverse(rb(r))%P
        for r in add:
            assert ptr(r)not in state;state[ptr(r)]=r;acc=acc*element(rb(r))%P
        return acc
    def check_ord(t,state,pov,row,j):
        # Corpus scan established all originals have one input. Cache public
        # actual witness verification only by full preimage and spent
        # script/value identity, never by arbitrary input index or signature alone.
        op=t['inputs'][0]['previousOutpoint'];r=state[(he(op['transactionId']),op['index'])]
        assert pov>=r['daa'] and (not r['coinbase'] or pov-r['daa']>=200)
        k=(full(t),r['id'],r['index'],r['value'],r['version'],r['script'])
        prev=proof_cache.get(k)
        if prev is None:
            prev=verify_archive(t,[r],pov,row,j);proof_cache[k]=prev
        return dict(prev,row=row,ordinal=j,spent=r,add=outrows(t,pov,False,row))
    for i,b in enumerate(blocks):
        h=b['header']
        assert body['blake'](hb(h),b'BlockHash').hex()==h['hash']
        assert body['merkle']([txhash(t)for t in b['transactions']]).hex()==h['hashMerkleRoot']
        if i==0:
            assert root_of(1).hex()==h['utxoCommitment'];continue
        sp=selected[i];current=1<<i
        for j in parents[i]:current|=past[j]
        past.append(current)
        merges=[sp]+sorted(bits(current&~past[sp]&~(1<<i)),key=lambda j:work[j]);order[i]=merges
        if frames is not None and i<=len(frames):
            f=frames[i-1]
            assert f['id']==h['hash'] and f['declared_utxo_root']==h['utxoCommitment']
            assert f['window']['selected']==sp and f['window']['ordered_mergeset']==merges and f['window']['daa_score']==h['daaScore']
        pov=h['daaScore'];prior,acc=live[sp];state=prior.copy()
        cb=outrows(blocks[sp]['transactions'][0],pov,True,sp)
        acc=modify(state,acc,[],cb);sr=[]
        for source in merges:
            accepted=[];declined=[];remove=[];add=[]
            for j,t in enumerate(blocks[source]['transactions'][1:],1):
                ins=[(he(x['previousOutpoint']['transactionId']),x['previousOutpoint']['index'])for x in t['inputs']]
                reason=None
                if any(k not in state for k in ins):reason='MissingOutpoint'
                elif any(state[k]['coinbase'] and pov-state[k]['daa']<200 for k in ins):reason='Immature'
                if reason:
                    assert source!=sp
                    a=dict(row=source,ordinal=j,id=tid(t),full_hash=txhash(t),reason=reason)
                    declined.append(a);declines+=1
                    if len(decline_examples)<20:decline_examples.append(dict(child=i,**a))
                    continue
                a=check_ord(t,state,pov,source,j);accepted.append(a);remove.append(a['spent']);add+=a['add'];accepts+=1
            acc=modify(state,acc,remove,add)
            if i>=start and start>0:sr.append(dict(row=source,id=he(blocks[source]['header']['hash']),accepted=accepted,declined=declined,fees=sum(a['fee']for a in accepted),masses=plusm(accepted)))
        root=root_of(acc);assert root.hex()==h['utxoCommitment'],(corpus,i,root.hex(),h['utxoCommitment'])
        own=[check_ord(t,state,pov,i,j)for j,t in enumerate(b['transactions'][1:],1)];own_count+=len(own)
        max_rows=max(max_rows,len(state))
        if i in capture:
            rows=list(state.values());assert rr(rows)==root
            state_rows[i]=rows
        if i>=start and start>0:
            flat=[a for s in sr for a in s['accepted']]
            steps[i]=dict(row=i,selected=sp,merges=merges,pov=pov,header=he(h['hash']),root=root,row_count=len(state),rows=list(state.values()),coinbase_add=cb,
                              sources=sr,own=own,accepted=len(flat),declined=sum(len(s['declined'])for s in sr),fees=sum(a['fee']for a in flat),masses=plusm(flat))
        remaining[sp]-=1
        if remaining[sp]==0:del live[sp]
        if remaining[i]:live[i]=(state,acc)
        if i%500==0:print(corpus,'independent scanned row',i,'checked own',own_count,'declined',declines,flush=True)
    assert not live
    return steps,state_rows,order,dict(root_matched_rows=len(blocks),own_signature_checks=own_count,unique_full_witness_verifications=len(proof_cache),
            accepted_source_evaluations=accepts,declined_source_evaluations=declines,decline_examples=decline_examples,max_state_rows=max_rows,
            last_root=blocks[-1]['header']['utxoCommitment'])

def save(name,data):
    p=HERE/name
    if '--check' in sys.argv:assert p.read_text()==data,name
    else:p.write_text(data)
    print(name,hashlib.sha256(data.encode()).hexdigest(),flush=True)

def main():
    reference=json.load(open(HERE/'../archive-context-windows/source-receipt.json'));frames=reference['frames']
    roster=['namespace kaspa.historical_later'];core=['namespace kaspa.historical_later','// Original public source signatures (non-rooted single-input diagnostics).']
    native=['namespace kaspa.historical_later','// Exact rooted later archive branch replay; no regenerated signatures.']
    manifest={};scans={};hashes={};orders={}
    for corpus,name,sha,start,end,chunk in CASES:
        cfg,blocks,sha=load(name,sha);scans[corpus]=scan(cfg,blocks,sha)
        assert scans[corpus]['repeated_spent_outpoints']==0
        assert set(scans[corpus]['input_count_histogram'])<= {1}
        if '--audit-complete' in sys.argv:
            if corpus=='GorefNoTx':
                # Empty ordinary corpus, structural source scan only.
                scans[corpus]['replay']=dict(reason='No ordinary transactions in complete archive; no contextual spending scan needed.')
            else:
                _,_,_,stats=replay(corpus,blocks,len(blocks)-1,0,set(),frames if corpus=='Custom450' else None)
                scans[corpus]['replay']=stats
            print(corpus,scans[corpus],flush=True);continue
        if end==0:continue
        ids={b['header']['hash']:i for i,b in enumerate(blocks)}
        # Separate windows of 15/20 exact child rows. Window seeds are actual
        # predecessor roots, never arbitrary invented state.
        segments=[];capture=set()
        for low in range(start,end+1,chunk):
            high=min(low+chunk-1,end)
            seeds=sorted({ids[blocks[i]['header']['parentsByLevel'][0][0]] for i in range(low,high+1) if ids[blocks[i]['header']['parentsByLevel'][0][0]]<low})
            segments.append((low,high,seeds));capture.update(seeds)
        steps,states,orders_all,stats=replay(corpus,blocks,end,start,capture,frames if corpus=='Custom450' else None)
        required=set(capture);orders[corpus]={};label=corpus.lower()
        for i,r in steps.items():required.add(i);required.update(r['merges']);orders[corpus][i]=r['merges']
        hashes[corpus]={i:he(blocks[i]['header']['hash'])for i in sorted(required)}
        vm_rows=[start,end]
        for i in sorted(required):
            text=f'fn {label}_block_{i}()->ArchiveBlock{{{block_code(blocks[i],i)}}}'
            (core if i in vm_rows else native).append(text)
        for i in sorted(capture):
            native.append(f'fn {label}_seed_{i}()->Vec<kaspa.utxostate.Record>{{decode_seed({hx(b"".join(rb(r)for r in states[i]))})}}')
        for i in vm_rows:
            if not steps[i]['own']:continue
            a=steps[i]['own'][0];r=a['spent']
            core.append(f'''test "{corpus} genuine later row {i} original witness diagnostic only" {{
    let .Ok(b)=check(.{corpus},{label}_block_{i}()) else{{assert false;return}}
    let .Ok(s)=kaspa.utxostate.from_rows([{direct_code(r)}]) else{{assert false;return}}
    let .Ok(v)=verify(.{corpus},b,{a["ordinal"]},s,{steps[i]["pov"]}) else{{assert false;return}}
    assert v.id=={arr(a["id"])} && v.full_hash=={arr(a["full_hash"])}
    assert v.inputs.len()==1 && v.inputs[0].spent.daa_score=={r["daa"]} && v.inputs[0].spent.coinbase=={str(r["coinbase"]).lower()} && v.inputs[0].digest=={hx(a["digest"])}
    assert v.fee=={a["fee"]} && v.storage=={a["storage"]} && v.compute=={a["compute"]} && v.transient=={a["transient"]}
}}''')
        for low,high,seeds in segments:
            lines=[]
            for j,i in enumerate(seeds):
                lines.append(f'let .Ok(seed{j})=bind_source(.{corpus},{label}_block_{i}(),{label}_seed_{i}()) else{{assert false;return}}')
            lines.append('let states:Vec<Bound>=['+','.join(f'seed{j}.clone()'for j in range(len(seeds)))+']')
            indices={i:j for j,i in enumerate(seeds)}
            for i in range(low,high+1):
                r=steps[i];others=','.join(f'{label}_block_{m}()'for m in r['merges'][1:])
                step = [f'let .Ok(p{i})=accept_child(selected,[{others}],{label}_block_{i}()) else{{assert false;return}}',
                      f'assert fees(p{i})=={r["fees"]} && masses(p{i})=={litvec(r["masses"])} && accepted_count(p{i})=={r["accepted"]} && declined_count(p{i})=={r["declined"]}',
                      f'let b{i}=child_bound(p{i});assert at(b{i})=={i} && root(b{i})=={hx(r["root"])} && kaspa.utxostate.count(state(b{i}))=={r["row_count"]}',
                      f'let cb{i}=coinbase_diff(p{i});assert cb{i}.remove.len()==0 && cb{i}.add.len()=={len(r["coinbase_add"])}',
                      f'for cb in cb{i}.add{{assert cb.coinbase && cb.daa_score=={r["pov"]}}}',
                      f'assert source_count(p{i})=={len(r["sources"])}']
                for k,sr in enumerate(r['sources']):
                    x=f's{i}_{k}'
                    step += [f'let .Some({x})=source_receipt(p{i},{k}) else{{assert false;return}}',
                              f'assert {x}.row=={sr["row"]} && {x}.id=={arr(sr["id"])} && {x}.fees=={sr["fees"]} && {x}.accepted.len()=={len(sr["accepted"])} && {x}.declined.len()=={len(sr["declined"])}']
                    for j,a in enumerate(sr['accepted']):
                        y=f'{x}.accepted[{j}]'
                        step += [f'assert {y}.id=={arr(a["id"])} && {y}.full_hash=={arr(a["full_hash"])} && {y}.ordinal=={a["ordinal"]} && {y}.fee=={a["fee"]} && {y}.inputs[0].digest=={hx(a["digest"])}',
                                  f'assert {y}.inputs[0].spent.tx_id=={hx(a["spent"]["id"])} && {y}.inputs[0].spent.index=={a["spent"]["index"]} && {y}.inputs[0].spent.daa_score=={a["spent"]["daa"]}']
                    for j,a in enumerate(sr['declined']):
                        y=f'{x}.declined[{j}]'
                        step.append(f'assert {y}.id=={arr(a["id"])} && {y}.full_hash=={arr(a["full_hash"])} && {y}.ordinal=={a["ordinal"]} && {y}.reason==DeclineReason.{a["reason"]}')
                step += [f'let o{i}=own_spends(p{i});assert o{i}.len()=={len(r["own"])}']
                for j,a in enumerate(r['own']):
                    step.append(f'assert o{i}[{j}].id=={arr(a["id"])} && o{i}[{j}].inputs[0].digest=={hx(a["digest"])} && o{i}[{j}].inputs[0].spent.daa_score=={a["spent"]["daa"]}')
                # Reduce compiler lexical resolver nesting by making each
                # child receipt check an independent helper with an explicit
                # fail-closed Option. The test retains exact sealed Bound chain.
                checks=[]
                for line in step:
                    line=line.replace('else{assert false;return}','else{return .None}')
                    if line.startswith('assert '):line='if !('+line[len('assert '):]+'){return .None}'
                    elif '{assert ' in line:
                        lead,condition=line.split('{assert ',1)
                        line=lead+'{if !('+condition[:-1]+'){return .None}}'
                    checks.append(line)
                checks.append(f'.Some(b{i}.clone())')
                native.append(f'fn {label}_verify_{i}(selected:Bound)->Option<Bound>{{\n    '+'\n    '.join(checks)+'\n}')
                lines.append(f'let .Some(b{i})={label}_verify_{i}(states[{indices[r["selected"]]}]) else{{assert false;return}}')
                indices[i]=len(indices);lines.append(f'states.push(b{i}.clone())')
            # At each endpoint independently rebuild the full Blood MuHash
            # rather than trusting incremental accumulator or exported labels.
            lines += [f'let .Ok(rebuilt)=kaspa.utxocommitment.from_rows(rows(b{high})) else{{assert false;return}}',
                      f'assert kaspa.utxocommitment.root(rebuilt)==.Some({hx(steps[high]["root"])})',
                      f'assert kaspa.utxostate.equal(kaspa.utxocommitment.current(rebuilt),state(b{high}))']
            native.append(f'test "native {corpus} actual rows {low} to {high}" {{\n    '+'\n    '.join(lines)+'\n}')
        core.append(f'''test "{corpus} later actual source rejects missing complete prestate" {{
    assert bind_source(.{corpus},{label}_block_{start}(),[]) is .Err(.RootMismatch({start}))
}}''')
        # Explicit incomplete-view negative, not a genuine archived decline.
        if steps[start]['own']:
            core.append(f'''test "{corpus} incomplete view diagnostic not archive acceptance" {{
    let .Ok(b)=check(.{corpus},{label}_block_{start}()) else{{assert false;return}}
    let .Ok(s)=kaspa.utxostate.from_rows([]) else{{assert false;return}}
    let .Ok(r)=source_batch(.{corpus},b,s,{steps[start]["pov"]},false) else{{assert false;return}}
    assert r.accepted.len()==0 && r.declined.len()=={len(steps[start]["own"])}
    for d in r.declined{{assert d.reason==DeclineReason.MissingOutpoint}}
    assert source_batch(.{corpus},b,s,{steps[start]["pov"]},true) is .Err(.SelectedDeclined({start},1))
}}''')
        manifest[corpus]=dict(archive_sha256=sha,config=cfg,start=start,end=end,seeds={i:dict(root=rr(states[i]),rows=states[i])for i in sorted(capture)},steps=steps,independent_prefix_stats=stats)
        print(corpus,'rows',start,end,'accepted',sum(r['accepted']for r in steps.values()),'declined',sum(r['declined']for r in steps.values()),'own',sum(len(r['own'])for r in steps.values()),'final',steps[end]['root'].hex(),steps[end]['row_count'],flush=True)
    if '--audit-complete' in sys.argv:
        save('complete-corpus-audit.json',json.dumps(conv(scans),indent=2)+'\n');return
    # Use sorted archive row identities; static checked roster derived from
    # complete known prefix, not a caller-supplied authorization claim.
    roster+=['fn expected_hash(c:Corpus,row:u64)->Option<[u8;32]>{']
    for c,d in hashes.items():
        roster.append(f'    if c==Corpus.{c}{{')
        for i,h in d.items():roster.append(f'        if row=={i}{{return .Some({arr(h)})}}')
        roster.append('    }')
    roster+=['    .None','}','fn expected_merges(c:Corpus,selected:u64,child:u64)->Option<Vec<u64>>{']
    for c,d in orders.items():
        for i,m in d.items():roster.append(f'    if c==Corpus.{c}&&selected=={m[0]}&&child=={i}{{return .Some({arr(m[1:])})}}')
    roster+=['    .None','}']
    for name,data in [('archive_roster.blood','\n'.join(roster)+'\n'),('public_diagnostic_tests.blood','\n\n'.join(core)+'\n'),('native-full-tests.blood.native','\n'.join(native)+'\n'),('source-receipt.json',json.dumps(conv(manifest),indent=2)+'\n'),('source-structural-scan.json',json.dumps(conv(scans),indent=2)+'\n')]:save(name,data)
if __name__=='__main__':main()
