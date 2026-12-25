#!/usr/bin/env python3
"""Deterministic pinned public RPC transaction projection and dependency vectors.
Offline, no signing, no network. The RPC wire projection is newly encoded from
original public canonical bytes, not a captured RPC packet.
"""
from pathlib import Path
import hashlib,json,gzip,runpy,sys,copy,heapq
from fractions import Fraction
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent; P=HERE.parent; ROOT=P.parent
old=runpy.run_path(str(P/'historical-transaction-acceptance/generate_vectors.py'),run_name='archive_ref')
tn=runpy.run_path(str(P/'tn10-transaction-evidence/generate_vectors.py'),run_name='current_ref')
body=old['body'];arr=old['arr'];hx=old['hx'];he=bytes.fromhex;rb=old['rb']
def sha(b):return hashlib.sha256(b).hexdigest()
def source(name,want):
    b=(P/name).read_bytes();assert sha(b)==want;return json.loads(b)
def save(name,data):
    f=HERE/name
    if '--check'in sys.argv: assert f.read_text()==data,name
    else:f.write_text(data)
    print(name,sha(data.encode()),flush=True)
def var(n):
    assert 0<=n<=2**64-1
    out=bytearray()
    while n>=128:out.append(n&127|128);n>>=7
    out.append(n);return bytes(out)
def n(f,x):return var(f<<3)+var(x)if x else b''
def msg(f,b):return var(f<<3|2)+var(len(b))+b
def text(f,x):return msg(f,x.encode())if x else b''
def input_wire(i):
    p=i['previousOutpoint'];return (msg(1,text(1,p['transactionId'])+n(2,p['index']))+text(2,i['signatureScript'])
        +n(3,i['sequence'])+n(5,i['sigOpCount'])+n(6,i['computeBudget']))
def output_wire(o):
    assert o['covenant'] is None;spk=he(o['scriptPublicKey'])
    return n(1,o['value'])+msg(2,n(1,int.from_bytes(spk[:2],'little'))+text(2,spk[2:].hex()))
def wire(t):
    return (n(1,t['version'])+b''.join(msg(2,input_wire(i))for i in t['inputs'])+
        b''.join(msg(3,output_wire(o))for o in t['outputs'])+n(4,t['lockTime'])+text(5,t['subnetworkId'])+
        n(6,t['gas'])+text(8,t['payload'])+n(10,t['storageMass']))
def vid(t):return body['txid'](t).hex()
def witness(t):return 'Unsigned' if all(not i['signatureScript']for i in t['inputs'])else 'PresentUnverified' if all(i['signatureScript']for i in t['inputs'])else 'Partial'
def rec(t,source):
    c=body['full'](t);return {'source':source,'txid':vid(t),'full_hash':body['blake'](c,b'TransactionHash').hex(),
        'canonical':c.hex(),'rpc_projection':wire(t).hex(),'witness':witness(t),'inputs':len(t['inputs']),
        'outputs':len(t['outputs']),'output_total':sum(o['value']for o in t['outputs']),'storage_mass':t['storageMass'],'version':t['version']}
def expect(rec):
    return f'''    assert id(d)=={arr(he(rec['txid']))} && full_hash(d)=={arr(he(rec['full_hash']))}
    assert canonical(d)=={hx(he(rec['canonical']))}
    assert encode_wire(d) is .Ok(w) && w=={hx(he(rec['rpc_projection']))}
    let v=review(d)
    assert v.inputs=={rec['inputs']} && v.outputs=={rec['outputs']} && v.output_total=={rec['output_total']} && v.declared_storage_mass=={rec['storage_mass']}
    assert v.version=={rec['version']} && v.witness==WitnessState.{rec['witness']} && !v.signatures_verified && !v.storage_mass_verified && !v.fee_verified && !v.live_admission_allowed'''
def roundtrip(label,record):
    return f'''test "{label}" {{
    let .Ok(d)=decode_wire({hx(he(record['rpc_projection']))}) else{{assert false;return}}
{expect(record)}
    let .Ok(c)=from_canonical(canonical(d)) else{{assert false;return}}
    assert id(c)==id(d) && full_hash(c)==full_hash(d)
}}'''
def graph(txs):
    ids={vid(t):t for t in txs};parents={k:set()for k in ids};edges=[];children={k:set()for k in ids}
    owners=set()
    for k,t in ids.items():
        for idx,i in enumerate(t['inputs']):
            p=i['previousOutpoint'];q=p['transactionId'],p['index'];assert q not in owners;owners.add(q)
            if q[0] in ids:
                assert q[1]<len(ids[q[0]]['outputs'])
                parents[k].add(q[0]);children[q[0]].add(k);edges.append(dict(child=k,parent=q[0],input_index=idx,output_index=q[1]))
    todo=[k for k,v in parents.items()if not v];heapq.heapify(todo);order=[]
    while todo:
        k=heapq.heappop(todo);order.append(k)
        for c in children[k]:
            parents[c].remove(k)
            if not parents[c]:heapq.heappush(todo,c)
    assert len(order)==len(ids)
    return dict(edges=sorted(edges,key=lambda e:(e['child'],e['input_index'])),order=order)
def main():
    refs={x:sha((ROOT/x).read_bytes())for x in ['rpc/grpc/core/proto/rpc.proto','rpc/grpc/core/src/convert/tx.rs',
       'rpc/core/src/model/tx.rs','rpc/core/src/convert/tx.rs','mining/src/mempool/model/orphan_pool.rs',
       'mining/src/mempool/model/transactions_pool.rs','mining/src/mempool/populate_entries_and_try_validate.rs']}
    ar=source('historical-indexed-state-replay/source-receipt.json','67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53')
    ts=source('tn10-transaction-evidence/public-body-source.json','14ee3f2d5d64ebdab0d2a10c1ffc2b38e3eadcb6f1ed9f41e0c1b26e63cf3801')
    ap=ROOT/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
    assert sha(ap.read_bytes())=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
    with gzip.open(ap,'rt')as f:_=next(f);blocks=[json.loads(next(f))for _ in range(1985)]
    earlier={str(r):blocks[r]['transactions'][1]for r in (687,688,689,690,1984)}
    a={k:rec(t,'public Custom450 normalized Go reference source '+k)for k,t in earlier.items()}
    ex={b['row']:b for b in ts['exact_bodies']}
    current={(r,j):tn['parse'](he(ex[r]['preimages'][j]))for r,j in [(21,1),(21,2),(26,1),(62,1),(62,2),(65,1),(99,1)]}
    cur={str(r)+'_'+str(j):rec(t,'public TN10 exact body projection '+str(r)+'/'+str(j))for (r,j),t in current.items()}
    for (r,j),t in current.items():
        assert vid(t)==ex[r]['transaction_ids'][j] and body['blake'](body['full'](t),b'TransactionHash').hex()==ex[r]['full_hashes'][j]
    base=copy.deepcopy(earlier['688']);base['inputs'][0]['previousOutpoint']=dict(transactionId='12'*32,index=3);base['inputs'][0]['signatureScript']='';base['outputs'][0]['value']=500;base['outputs'][1]['value']=333
    base['storageMass']=6
    v1=copy.deepcopy(base);v1['version']=1;v1['inputs'][0]['sigOpCount']=0;v1['inputs'][0]['computeBudget']=9;v1['inputs'][0]['sequence']=2**64-1
    v1['payload']='010203';v1['lockTime']=2**64-1
    child=copy.deepcopy(base);child['inputs'][0]['previousOutpoint']=dict(transactionId=vid(base),index=1);child['outputs'][0]['value']=201;child['outputs'][1]['value']=111
    third=copy.deepcopy(child);third['inputs'][0]['previousOutpoint']=dict(transactionId=vid(child),index=0);third['inputs'].append(dict(previousOutpoint=dict(transactionId=vid(child),index=1),signatureScript='',sigOpCount=1,computeBudget=0,sequence=0))
    partial=copy.deepcopy(third);partial['inputs'][0]['signatureScript']='01' # deliberately invalid placeholder; no cryptographic signature
    bad=copy.deepcopy(base);bad['inputs'][0]['previousOutpoint']=dict(transactionId=vid(base),index=7)
    conflict=copy.deepcopy(base);conflict['outputs'][0]['value']-=1
    variant=copy.deepcopy(base);variant['inputs'][0]['signatureScript']='00'
    syn={k:rec(t,'synthetic public non-signing draft '+k)for k,t in {'base':base,'v1':v1,'child':child,'third':third,'partial':partial,'bad':bad,'conflict':conflict,'variant':variant}.items()}
    assert vid(base)==vid(variant) and syn['base']['full_hash']!=syn['variant']['full_hash']
    vm=['namespace kaspa.rpc_transaction_admission','priv fn hex_bytes(s:str)->Vec<u8>{let b:Vec<u8>=[];for i in 0..s.len()/2{let a=s.byte(i*2);let c=s.byte(i*2+1);b.push((if a>=97{a-87}else{a-48})*16+(if c>=97{c-87}else{c-48}))};move b}']
    for k in ('base','v1','partial'): vm.append(roundtrip('strict RPC projection '+k,syn[k]))
    vm.append(roundtrip('actual public signed archive RPC projection preserves exact identity',a['688']))
    vm.append(roundtrip('actual current TN10 signed multi-input RPC projection row26',cur['26_1']))
    vm.append(roundtrip('actual current TN10 signed multi-input RPC projection row65',cur['65_1']))
    w=wire(base)
    vm.append(f'''test "typed mass aliases and commitment variant fail closed" {{
    assert mass_alias(.Some(0),.None)==.Ok(0) && mass_alias(.None,.Some(42))==.Ok(42)
    assert mass_alias(.Some(42),.Some(42))==.Ok(42)
    assert mass_alias(.None,.None)==.Err(.MissingField) && mass_alias(.Some(0),.Some(42))==.Err(.MassFieldMismatch)
    let .Ok(d)=decode_wire({hx(w)}) else{{assert false;return}}
    let t=fields(d);t.inputs[0].budget=1
    assert from_fields(t) is .Err(.CommitMismatch)
    t.inputs[0].budget=0;t.outputs[0].has_covenant=true
    assert from_fields(t) is .Err(.UnsupportedCovenant)
    t.outputs[0].has_covenant=false;t.inputs.push(t.inputs[0].clone())
    assert from_fields(t) is .Err(.Policy(.ConsensusIsolation(.TxDuplicateInputs)))
}}''')
    # Independent exact protobuf tag/length mutations.
    inp=base['inputs'][0];out=base['outputs'][0]
    enc=msg(2,input_wire(inp));outs=b''.join(msg(3,output_wire(o))for o in base['outputs']);tail=text(5,base['subnetworkId'])+n(10,6)
    tests=[('duplicate scalar',w+n(10,9),'Encoding'),('unknown tag',w+n(11,2),'Encoding'),('truncated field',w[:-1],'Encoding'),
        ('nonminimal tag',bytes([0x92,0])+w[1:],'Encoding'),('overflow varint',w+b'\x80'*10+b'\x02','Encoding'),
        ('malformed hex',w.replace(b'12'*32,b'g2'+b'12'*31,1),'Encoding'),
        ('outpoint index overflow',msg(2,msg(1,text(1,'12'*32)+n(2,2**32)))+outs+tail,'Bounds'),
        ('sigop overflow',msg(2,input_wire(inp).replace(n(5,1),n(5,256)))+outs+tail,'Bounds'),
        ('budget overflow',msg(2,input_wire(inp)+n(6,65536))+outs+tail,'Bounds'),
        ('input missing outpoint',msg(2,n(5,1))+outs+tail,'MissingField'),
        ('output missing spk',enc+msg(3,n(1,10))+tail,'MissingField'),
        ('subnetwork missing',enc+outs+n(10,6),'MissingField'),
        ('verbose top-level',w+msg(9,b''),'UnsupportedMetadata'),
        ('verbose nested input',msg(2,input_wire(inp)+msg(4,b''))+outs+tail,'UnsupportedMetadata'),
        ('verbose nested output',enc+msg(3,output_wire(out)+msg(3,b''))+tail,'UnsupportedMetadata'),
        ('covenant unsupported',enc+msg(3,output_wire(out)+msg(4,b''))+tail,'UnsupportedCovenant'),
        ('v0 budget supplied',msg(2,input_wire(inp)+n(6,1))+outs+tail,'CommitMismatch'),
        ('v1 legacy sigop supplied',n(1,1)+w,'CommitMismatch'),
        ('version > u16',n(1,65536)+w,'Bounds'),('version unsupported',n(1,2)+w,'UnsupportedVersion'),
        ('script version overflow',enc+msg(3,n(1,10)+msg(2,n(1,65536)))+tail,'Bounds')]
    vm.append('test "strict malformed wire and unsupported metadata/covenants" {\n    '+'\n    '.join(f'assert decode_wire({hx(b)}) is .Err(.{e})'for name,b,e in tests)+'\n}')
    vm.append(f'''test "protobuf fields can be reordered and hex uppercase normalizes" {{
    let .Ok(d)=decode_wire({hx(tail+outs+enc)}) else{{assert false;return}}
    assert id(d)=={arr(he(syn['base']['txid']))}
    let .Ok(u)=decode_wire({hx(w.replace(b'12'*32,b'12'*32).replace(he(base['outputs'][0]['scriptPublicKey'])[2:].hex().encode(),he(base['outputs'][0]['scriptPublicKey'])[2:].hex().upper().encode()))}) else{{assert false;return}}
    assert encode_wire(u) is .Ok(v) && v=={hx(w)}
    assert decode_wire([0u8;262145]) is .Err(.Bounds)
}}''')
    for k in ('base','child','third','bad','conflict','variant'):
        vm.append(f'priv fn syn_{k}()->Result<Draft,Error>{{decode_wire({hx(he(syn[k]["rpc_projection"]))})}}')
    sg=graph([base,child,third])
    vm.append(f'''test "dependency graph reverse arrival exact outpoint edges and eviction" {{
    let .Ok(base)=syn_base() else{{assert false;return}}
    let .Ok(child)=syn_child() else{{assert false;return}}
    let .Ok(third)=syn_third() else{{assert false;return}}
    let .Ok(bad)=syn_bad() else{{assert false;return}}
    let .Ok(conflict)=syn_conflict() else{{assert false;return}}
    let .Ok(variant)=syn_variant() else{{assert false;return}}
    let .Ok(g3)=stage(empty_graph(),third) else{{assert false;return}}
    let .Ok(g2)=stage(g3,child) else{{assert false;return}}
    let .Ok(g)=stage(g2,base) else{{assert false;return}}
    let .Ok(r)=inspect_graph(g) else{{assert false;return}}
    assert r.order==[{','.join(hx(he(k))for k in sg['order'])}] && r.edges.len()==3 && !r.live_admission_allowed
    assert stage(g,base) is .Err(.AlreadyStaged)
    assert stage(g,variant) is .Err(.WitnessVariant)
    assert stage(g,conflict) is .Err(.InputConflict)
    assert stage(g,bad) is .Err(.ImpossibleOutpoint)
    let .Ok(a)=stage(empty_graph(),bad) else{{assert false;return}}
    assert stage(a,base) is .Err(.ImpossibleOutpoint) && graph_count(a)==1
    assert direct_children(g,id(base))==.Ok([{hx(he(syn['child']['txid']))}])
    let .Ok(drop)=remove(g,id(base),false) else{{assert false;return}}
    assert graph_count(drop)==2 && graph_count(g)==3
    let .Ok(all)=remove(g,id(base),true) else{{assert false;return}}
    assert graph_count(all)==0 && graph_bytes(all)==0
}}''')
    # Native state tests reuse exact original archive root seed and existing
    # canonical row decoder from prior reproducible fixture generator.
    native=['namespace kaspa.rpc_transaction_admission']
    original=(P/'mempool-validation/native-full-tests.blood.native').read_text()
    native.append(original[original.index('fn read_num'):original.index('fn ab688')])
    native.append(original[original.index('fn ab688'):original.index('fn ab687')])
    native.append(original[original.index('fn seed688'):original.index('fn seed1984')])
    seed=ar['selected_seeds']['688'];keys={(r['id'],r['index'])for r in seed['rows']}
    received=[s['accepted'][0]for s in ar['actual_children']['691']['sources']]
    assert all((r['spent']['id'],r['spent']['index'])in keys for r in received)
    rank=sorted(received,key=lambda r:(Fraction(r['fee'],max(r['compute'],r['storage'],(r['transient']+1)//2)),r['fee'],r['id']),reverse=True)
    assert [r['row']for r in rank]==[689,687,690,688]
    native.append('test "native four distinct genuine signed archive drafts recheck same authenticated root and deterministic ready order" {\n'
        '    let .Ok(b)=kaspa.historical_indexed.bind_source(.Custom450,ab688(),seed688()) else{assert false;return}\n'
        '    let .Ok(s)=kaspa.utxo_availability.from_archive(b) else{assert false;return}\n'
        '    let g=empty_graph()\n'+'\n'.join(f'    let .Ok(d{j})=decode_wire({hx(he(a[str(j)]["rpc_projection"]))}) else{{assert false;return}}\n'
        f'    let .Ok(g{j})=stage(g,d{j}) else{{assert false;return}};g=move g{j}'for j in [688,690,687,689,1984])+
        '\n    let .Ok(e)=evaluate_fixture(g,b,s,kaspa.mempool_validation.permissive_policy()) else{assert false;return}\n'
        '    let r=ready_queue(e);assert r.len()==4 && graph_count(g)==5\n'+ '\n'.join(
        f'    assert r[{i}].id=={arr(he(v["id"]))} && r[{i}].fee=={v["fee"]} && r[{i}].mass=={max(v["compute"],v["storage"],(v["transient"]+1)//2)}'for i,v in enumerate(rank))+
        f'\n    let rs=reports(e);let missing:u64=0;for v in rs{{if v.id=={arr(he(a["1984"]["txid"]))}{{assert v.reason==Waiting.MissingExternalUtxo && v.missing_external.len()==1;missing+=1}};assert !v.live_admission_allowed}};assert missing==1\n'
        '    let .Ok(strict)=evaluate_fixture(g,b,s,kaspa.mempool_validation.strict_policy()) else{assert false;return}\n'
        '    assert ready_queue(strict).len()==0\n'
        '    let n:u64=0;for v in reports(strict){if v.reason==Waiting.Rejected{n+=1}};assert n==4\n'
        '}')
    # True public source 688 with existing signature removed, only
    # economics review; same ID but never valid signed admission.
    native.append(f'''test "native unsigned draft review exact rooted economics without signature claim" {{
    let .Ok(b)=kaspa.historical_indexed.bind_source(.Custom450,ab688(),seed688()) else{{assert false;return}}
    let .Ok(s)=kaspa.utxo_availability.from_archive(b) else{{assert false;return}}
    let .Ok(signed)=decode_wire({hx(he(a["688"]["rpc_projection"]))}) else{{assert false;return}}
    let t=fields(signed);t.inputs[0].signature_script=[]
    let .Ok(d)=from_fields(t) else{{assert false;return}}
    assert id(d)==id(signed) && full_hash(d)!=full_hash(signed) && review(d).witness==WitnessState.Unsigned
    let .Ok(e)=review_fixture_economics(d,b,s) else{{assert false;return}}
    assert e.input_total==22000000000 && e.output_total==21999999999 && e.fee==1
    assert e.computed_storage_mass==0 && e.storage_mass_matches && e.coinbase_maturity_verified && e.sequence_finalized
    assert !e.signatures_verified && !e.live_admission_allowed
    let .Ok(g)=stage(empty_graph(),d) else{{assert false;return}}
    let .Ok(v)=evaluate_fixture(g,b,s,kaspa.mempool_validation.permissive_policy()) else{{assert false;return}}
    assert ready_queue(v).len()==0 && reports(v)[0].reason==Waiting.UnsignedDraft
    t.storage_mass=1
    let .Ok(m)=from_fields(t) else{{assert false;return}}
    let .Ok(me)=review_fixture_economics(m,b,s) else{{assert false;return}}
    assert !me.storage_mass_matches && me.fee==1
    t.outputs[0].value=22000000000
    let .Ok(over)=from_fields(t) else{{assert false;return}}
    assert review_fixture_economics(over,b,s) is .Err(.Amount)
    let .Ok(later)=decode_wire({hx(he(a["1984"]["rpc_projection"]))}) else{{assert false;return}}
    assert review_fixture_economics(later,b,s) is .Err(.Availability(.AbsentInput(0)))
}}''')
    # Genuine current graph: all 7 actual signed canonical witnesses,
    # no available authenticated current state or admission decision.
    cg=graph(list(current.values()))
    code=['    let g=empty_graph()']
    for (r,j) in reversed(list(current)):
        label=f'{r}_{j}';code.append(f'    let .Ok(d{label})=decode_wire({hx(he(cur[label]["rpc_projection"]))}) else{{assert false;return}}')
        code.append(f'    let .Ok(g{label})=stage(g,d{label}) else{{assert false;return}};g=move g{label}')
    code.append('    let .Ok(r)=inspect_graph(g) else{assert false;return}')
    code.append(f'    assert r.entries==7 && r.edges.len()=={len(cg["edges"])} && !r.live_admission_allowed')
    code.append(f'    assert r.order==[{",".join(hx(he(k))for k in cg["order"])}]')
    for i,x in enumerate(cg['edges']):
        code.append(f'    assert r.edges[{i}].child=={arr(he(x["child"]))} && r.edges[{i}].parent=={arr(he(x["parent"]))} && r.edges[{i}].input_index=={x["input_index"]} && r.edges[{i}].output_index=={x["output_index"]}')
    native.append('test "native genuine seven current signed RPC projections exact dependency graph, never admission" {\n'+'\n'.join(code)+'\n}')
    # Reuse already generated current public authenticated body-capture
    # functions, but force our newly decoded wire through current policy.
    native.append(original[original.index('fn current_headers'):original.index('test "native actual signed')])
    h=tn['header_source'](); clock=max(int(x['header']['timestamp'])for x in h)
    native.append(f'''test "native current wire projection current signed contexts keep availability gates closed" {{
    let h=current_headers()
    let .Ok(b)=kaspa.tn10_bundle.open_bundle(h,{hx(he(tn["BUNDLE_PIN"]))},{clock}) else{{assert false;return}}
    let .Ok(c)=kaspa.tn10_tx_evidence.open_capture(b,h,current_bodies(h)) else{{assert false;return}}
    let .Ok(d26)=decode_wire({hx(he(cur['26_1']['rpc_projection']))}) else{{assert false;return}}
    let .Ok(d65)=decode_wire({hx(he(cur['65_1']['rpc_projection']))}) else{{assert false;return}}
    let .Ok(r)=current_policy(c,26,1,d26,kaspa.mempool_validation.strict_policy()) else{{assert false;return}}
    assert r.fee_policy_passed && r.availability.actual_signatures_verified==2 && !r.live_admission_allowed
    assert r.availability.authenticated_membership_count==0 && !r.availability.authenticated_prestate_available
    let .Ok(r2)=current_policy(c,65,1,d65,kaspa.mempool_validation.strict_policy()) else{{assert false;return}}
    assert r2.fee_policy_passed && r2.availability.actual_signatures_verified==2 && !r2.live_admission_allowed
    assert current_policy(c,26,1,d65,kaspa.mempool_validation.strict_policy()) is .Err(.Policy(.IdentityMismatch))
}}''')
    save('source-receipt.json',json.dumps(dict(reference_sha256=refs,archive=a,current=cur,synthetic=syn,malformed=[dict(case=n,wire=b.hex(),error=e)for n,b,e in tests],synthetic_graph=sg,current_graph=cg,
       archive_ready_rank=[dict(row=v['row'],id=v['id'],fee=v['fee'],mass=max(v['compute'],v['storage'],(v['transient']+1)//2))for v in rank]),indent=2)+'\n')
    save('rpc-tests.blood','\n\n'.join(vm)+'\n')
    save('native-full-tests.blood.native','\n\n'.join(native)+'\n')
if __name__=='__main__':main()
