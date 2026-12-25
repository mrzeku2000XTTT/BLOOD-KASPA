#!/usr/bin/env python3
"""Offline immutable public TN10 corpus and signature-context oracle.
Import only a previously authorized exact raw batch; no network/signing.
"""
from pathlib import Path
import json,gzip,sys,hashlib,runpy,collections
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;P=HERE.parent
s=runpy.run_path(str(P/'cli-replay/smoke_same_block.py'),run_name='same_block')
body=runpy.run_path(str(P/'block-body-validation/generate.py'),run_name='body_reference')
old=runpy.run_path(str(P/'historical-transaction-acceptance/generate_vectors.py'),run_name='public_sig_reference')
arr=body['arr'];q=body['q'];he=bytes.fromhex
hx=lambda b:'hex_bytes("'+b.hex()+'")'
h=lambda b:hashlib.blake2b(b,key=b'TransactionSigningHash',digest_size=32).digest()
full=body['full'];tid=body['txid'];merkle=body['merkle'];b2=body['blake']
RAW_SHA='e04a16f1c021b0aea8b1fb1935755080934c8472da41fb7ec081b44e089b364e'
HEADER_SHA='6b31af1832280d1e4c849e82da480234a4e8ad06e4b4563e7de1e95b3ea598ac'
BUNDLE_PIN='f6ece4c1bf1b9c121d7390515d771ac7d1215948fc8cb8f5697f0d5f1d60cfa1'
def header_source():
    p=P/'tn10-header-bundle-context/public-header-bundle.json.gz'
    assert hashlib.sha256(p.read_bytes()).hexdigest()==HEADER_SHA
    d=json.load(gzip.open(p,'rt'));assert d['original_batch_sha256']==RAW_SHA
    result=[]
    for row in d['rows']:
        pre=s['header'](row['header']);assert b2(pre,b'BlockHash').hex()==row['id']
        result.append(dict(row))
    pin=hashlib.sha256(b'KBTN1001'+q(len(result))+b''.join(he(r['id'])+q(len(s['header'](r['header'])))+s['header'](r['header'])for r in result)).hexdigest()
    assert pin==BUNDLE_PIN
    return result
def write_exact(name,data):
    p=HERE/name
    if '--check' in sys.argv:assert p.read_text()==data,name
    else:p.write_text(data)
    print(name,hashlib.sha256(data.encode()).hexdigest(),flush=True)
def import_raw(path,headers):
    data=path.read_bytes();assert hashlib.sha256(data).hexdigest()==RAW_SHA
    raw=json.loads(data);assert len(raw['blocks'])==len(headers)==251
    output=[];excluded=[];raw_producers=set();raw_refs=[]
    for j,b in enumerate(raw['blocks']):
        assert b['verboseData']['hash']==headers[j]['id'] and s['header'](b['header'])==s['header'](headers[j]['header'])
        for t in b['transactions']:
            for i,o in enumerate(t['outputs']):raw_producers.add((t['verboseData']['transactionId'],i))
            for i in t['inputs']:p=i['previousOutpoint'];raw_refs.append((p['transactionId'],p['index']))
        ts=[s['transaction'](t)for t in b['transactions']]
        if any(t['version']==1 and any(o['covenant']is not None for o in t['outputs'])for t in ts):
            excluded.append(dict(row=j,id=headers[j]['id'],transaction_count=len(ts),reason='UnsupportedCovenantProjection'));continue
        raws=[full(t)for t in ts];fh=[b2(p,b'TransactionHash').hex()for p in raws];ids=[tid(t).hex()for t in ts]
        assert fh==[t['verboseData']['hash']for t in b['transactions']]
        assert ids==[t['verboseData']['transactionId']for t in b['transactions']]
        assert merkle([he(x)for x in fh]).hex()==headers[j]['header']['hashMerkleRoot']
        output.append(dict(row=j,id=headers[j]['id'],preimages=[p.hex()for p in raws],transaction_ids=ids,full_hashes=fh))
    miss=[k for k in raw_refs if k not in raw_producers]
    raw_summary=dict(blocks=251,txs=sum(len(b['transactions'])for b in raw['blocks']),ordinary=sum(len(b['transactions'])-1 for b in raw['blocks']),
        input_refs=len(raw_refs),producer_any=len(raw_refs)-len(miss),missing_any=len(miss),unique_missing_any=len(set(miss)))
    assert len(output)==237 and len(excluded)==14 and sum(len(b['preimages'])for b in output)==576
    d=dict(original_batch_sha256=RAW_SHA,header_bundle_pin=BUNDLE_PIN,raw_structural_summary=raw_summary,
        exact_bodies=output,excluded_bodies=excluded)
    p=HERE/'public-body-source.json';encoded=json.dumps(d,indent=2)+'\n'
    if p.exists():assert p.read_text()==encoded
    else:p.write_text(encoded)
    print('Imported exact immutable public projection',len(output),'bodies, excluded',len(excluded),raw_summary,flush=True)
def parse(p):
    at=0
    def get(n):
        nonlocal at
        assert n<=len(p)-at;v=p[at:at+n];at+=n;return v
    def n(w=8):return int.from_bytes(get(w),'little')
    def v():return get(n())
    version=n(2);assert version in (0,1)
    ins=[]
    for _ in range(n()):
        a=dict(previousOutpoint=dict(transactionId=get(32).hex(),index=n(4)),signatureScript=v().hex())
        a['sigOpCount']=n(1)if version==0 else 0;a['sequence']=n();a['computeBudget']=n(2)if version==1 else 0;ins.append(a)
    outs=[]
    for _ in range(n()):
        amount=n();sv=get(2);script=v()
        if version==1:assert n(1)==0
        outs.append(dict(value=amount,scriptPublicKey=(sv+script).hex(),covenant=None))
    t=dict(version=version,inputs=ins,outputs=outs,lockTime=n(),subnetworkId=get(20).hex(),gas=n(),payload=v().hex())
    t['storageMass']=n()if version==1 or at<len(p)else 0
    assert at==len(p) and full(t)==p
    return t
def independent_digest(t,j,o):
    p=t['inputs'];i=p[j];spk=he(o['scriptPublicKey'])
    def outpoint(i):return he(i['previousOutpoint']['transactionId'])+q(i['previousOutpoint']['index'],4)
    def output(o):s=he(o['scriptPublicKey']);return q(o['value'])+s[:2]+q(len(s)-2)+s[2:]
    assert t['version']==0 and t['subnetworkId']==bytes(20).hex() and t['gas']==0 and t['payload']=='' and i['sigOpCount']==1
    assert len(spk)==36 and spk[:3]==b'\x00\x00\x20' and spk[-1]==0xac
    w=he(i['signatureScript']);assert len(w)==66 and w[0]==65 and w[-1]==1
    pre=q(0,2)+h(b''.join(map(outpoint,p)))+h(b''.join(q(a['sequence'])for a in p))+h(bytes(a['sigOpCount']for a in p))+outpoint(i)+spk[:2]+q(len(spk)-2)+spk[2:]+q(o['value'])+q(i['sequence'])+bytes([i['sigOpCount']])+h(b''.join(map(output,t['outputs'])))+q(t['lockTime'])+he(t['subnetworkId'])+q(t['gas'])+bytes(32)+bytes([1])
    digest=h(pre);assert old['pub'].oracle.verify('schnorr',spk[3:-1],digest,w[1:-1])=='Valid'
    return digest.hex()
def oracle(headers,source):
    assert source['original_batch_sha256']==RAW_SHA and source['header_bundle_pin']==BUNDLE_PIN
    ids={r['id']:i for i,r in enumerate(headers)}
    past=[]
    for j,r in enumerate(headers):
        a={j}
        for p in r['header']['parents'][0]['parentHashes']:
            if p in ids:assert ids[p]<j;a|=past[ids[p]]
        past.append(a)
    exact={b['row']:b for b in source['exact_bodies']};ts={};prods=collections.defaultdict(list);body_tape=b'KBTN10BODY1'+q(sum(len(b['preimages'])for b in exact.values()))
    for j,b in exact.items():
        assert b['id']==headers[j]['id']
        raw=list(map(he,b['preimages']));tx=[parse(p)for p in raw];assert [tid(t).hex()for t in tx]==b['transaction_ids']
        assert [b2(p,b'TransactionHash').hex()for p in raw]==b['full_hashes']
        assert merkle([he(d)for d in b['full_hashes']]).hex()==headers[j]['header']['hashMerkleRoot'];ts[j]=tx
        for k,t in enumerate(tx):
            id=b['transaction_ids'][k];fh=b['full_hashes'][k];body_tape+=q(j)+q(k)+he(id)+he(fh)
            for n,o in enumerate(t['outputs']):prods[id,n].append(dict(row=j,ordinal=k,block_id=b['id'],full_hash=fh,out=o))
    # Source duplicates are legitimate repeated production of identical output.
    for key,pp in prods.items():assert all(p['out']==pp[0]['out']for p in pp)
    req=[];proofs=[];complete=[];missing=collections.defaultdict(list);spe=collections.defaultdict(set)
    for j,txs in ts.items():
        b=exact[j]
        for k,t in enumerate(txs[1:],1):
            current=[];witness=[]
            for n,i in enumerate(t['inputs']):
                p=i['previousOutpoint'];key=p['transactionId'],p['index'];who=dict(row=j,ordinal=k,input=n,txid=b['transaction_ids'][k],full_hash=b['full_hashes'][k])
                spe[key].add(who['txid'])
                occurrences=prods[key];anc=[p for p in occurrences if p['row']<j and p['row']in past[j]]
                src=min(anc,key=lambda p:(p['row'],p['ordinal']))if anc else None
                status=1 if src else 2 if occurrences else 0
                need=dict(consumer=who,outpoint=dict(id=key[0],index=key[1]),status=status,source=None if src is None else {k:v for k,v in src.items()if k!='out'})
                req.append(need);current.append(need)
                if src:
                    digest=independent_digest(t,n,src['out']);p=dict(need=need,digest=digest,value=src['out']['value'],script=src['out']['scriptPublicKey'][4:])
                    witness.append(p);proofs.append(p)
                else:missing[key].append(who)
            if len(witness)==len(t['inputs']):
                ins=[p['value']for p in witness];outs=[o['value']for o in t['outputs']]
                assert len(ins)==len(outs)==2 and all(len(he(o['scriptPublicKey']))==36 for o in t['outputs'])
                mass=max(0,sum(10**12//x for x in outs)-sum(10**12//x for x in ins))
                assert mass==t['storageMass']
                complete.append(dict(row=j,ordinal=k,id=b['transaction_ids'][k],fee=sum(ins)-sum(outs),storage=mass,proofs=witness))
    status=collections.Counter(n['status']for n in req)
    tape=b'KBTN10TX1'+q(len(req))
    for n in req:
        c=n['consumer'];p=n['outpoint'];src=n['source']
        tape+=q(c['row'])+q(c['ordinal'])+q(c['input'])+he(c['txid'])+he(c['full_hash'])+he(p['id'])+q(p['index'],4)+bytes([n['status']])+q(src['row']if src else 2**64-1)+q(src['ordinal']if src else 2**64-1)
    assert len(req)==1783 and status=={0:1771,1:12} and len(missing)==1517
    assert [(a['row'],a['storage'])for a in complete]==[(26,631),(27,631),(30,631),(37,631),(65,319)]
    assert len({a['id']for a in complete})==2 and all(a['fee']==317600 for a in complete)
    assert sum(len(x)>1 for x in spe.values())==0
    return dict(requirements=req,missing_requirements=[dict(outpoint=dict(id=k[0],index=k[1]),consumers=v)for k,v in sorted(missing.items())],
             signature_proofs=proofs,complete_signature_diagnostics=complete,body_identity_pin=hashlib.sha256(body_tape).hexdigest(),
             requirements_pin=hashlib.sha256(tape).hexdigest(),summary=dict(bodies=237,txs=576,ordinary=339,refs=1783,observed=12,missing=1771,unknown=0,unique_missing=1517,distinct_conflicts=0))
def body_code(b,header):
    return f'Body{{row:{b["row"]},header:{hx(s["header"](header["header"]))},body:[{",".join(hx(he(p))for p in b["preimages"])}]}}'
def main():
    headers=header_source()
    if '--import-raw' in sys.argv:import_raw(Path(sys.argv[sys.argv.index('--import-raw')+1]),headers)
    source=json.loads((HERE/'public-body-source.json').read_text());r=oracle(headers,source)
    ex={b['row']:b for b in source['exact_bodies']}
    vm=['namespace kaspa.tn10_tx_evidence','fn hex_bytes(s:str)->Vec<u8>{let b:Vec<u8>=[];for i in 0..s.len()/2{let a=s.byte(i*2);let c=s.byte(i*2+1);b.push((if a>=97{a-87}else{a-48})*16+(if c>=97{c-87}else{c-48}))};move b}']
    # One signature per diagnostic, independent runtime cost. Actual large
    # producer body/header Merkle check is a separate test.
    unique=[p for p in r['signature_proofs']if p['need']['consumer']['row']in (26,62,65,99)]
    vmrows={p['need']['consumer']['row']for p in unique}|{p['need']['source']['row']for p in unique}
    for j in sorted(vmrows):
        vm.append(f'fn observed_{j}()->Body{{{body_code(ex[j],headers[j])}}}')
    for p in unique:
        n=p['need'];who=n['consumer'];src=n['source'];o=n['outpoint']
        vm.append(f'''test "actual public source {who["row"]} input {who["input"]} isolated true signature context" {{
    let .Ok(a)=checked(observed_{src["row"]}(),{arr(he(src["block_id"]))}) else{{assert false;return}}
    let .Ok(b)=checked(observed_{who["row"]}(),{arr(he(headers[who["row"]]["id"]))}) else{{assert false;return}}
    let .Some(p)=produced(a,{src["ordinal"]},{o["index"]}) else{{assert false;return}}
    assert p.value=={p["value"]}u64 && p.script=={hx(he(p["script"]))}
    let .Ok(d)=verify_produced(b.txs[{who["ordinal"]}].tx,{who["input"]},p) else{{assert false;return}}
    assert d=={hx(he(p["digest"]))}
}}''')
    p=unique[0];who=p['need']['consumer'];src=p['need']['source'];o=p['need']['outpoint']
    vm.append(f'''test "original body producer mutation cannot validate original signature" {{
    let .Ok(a)=checked(observed_{src["row"]}(),{arr(he(src["block_id"]))}) else{{assert false;return}}
    let .Ok(b)=checked(observed_{who["row"]}(),{arr(he(headers[who["row"]]["id"]))}) else{{assert false;return}}
    let .Some(p)=produced(a,{src["ordinal"]},{o["index"]}) else{{assert false;return}}
    p.value+=1
    assert verify_produced(b.txs[{who["ordinal"]}].tx,{who["input"]},p) is .Err(.InvalidSignature)
    p.key.index+=1
    assert standard_digest(b.txs[{who["ordinal"]}].tx,{who["input"]},p) is .Err(.UnsupportedContext)
}}''')
    full_body_native=vm[2:]
    vm=vm[:2]
    # VM known-answer test uses only actual original spender canonical preimage
    # and independently extracted real producer output. It does not construct
    # an unspent-state record, claim body authentication, or invent other
    # input values. Heavy full producer+spender bodies run in native only.
    for p in unique:
        n=p['need'];who=n['consumer'];src=n['source'];o=n['outpoint'];j=who['row'];k=who['ordinal']
        raw=ex[j]['preimages'][k]
        prod=f'Produced{{key:Outpoint{{id:{arr(he(o["id"]))},index:{o["index"]}}},value:{p["value"]}u64,version:0,script:{hx(he(p["script"]))},coinbase:false,occurrences:[Occurrence{{row:{src["row"]},ordinal:{src["ordinal"]},block_id:{arr(he(src["block_id"]))},full_hash:{arr(he(src["full_hash"]))}}}]}}'
        # Large 88-input partial transaction VM uses exact digest only. Native
        # verifies the actual witness against full source and spender bodies.
        mode='standard_digest' if j in (62,99) else 'verify_produced'
        vm.append(f'''test "actual public row{j} input{who["input"]} {mode} known answer only" {{
    let raw={hx(he(raw))}
    let .Some(t)=kaspa.body.parse_full(raw) else{{assert false;return}}
    let .Some(id)=kaspa.txhash.txid_v0(t) else{{assert false;return}}
    assert id=={hx(he(who["txid"]))} && h(b"TransactionHash",raw)==.Some({arr(he(who["full_hash"]))})
    let p={prod}
    let .Ok(d)={mode}(t,{who["input"]},p) else{{assert false;return}}
    assert d=={hx(he(p["digest"]))}
}}''')
    first=unique[0];n=first['need'];who=n['consumer'];src=n['source'];o=n['outpoint'];raw=ex[who['row']]['preimages'][who['ordinal']]
    prod=f'Produced{{key:Outpoint{{id:{arr(he(o["id"]))},index:{o["index"]}}},value:{first["value"]}u64,version:0,script:{hx(he(first["script"]))},coinbase:false,occurrences:[Occurrence{{row:{src["row"]},ordinal:{src["ordinal"]},block_id:{arr(he(src["block_id"]))},full_hash:{arr(he(src["full_hash"]))}}}]}}'
    vm.append(f'''test "actual public multi input wrong produced value changes digest and wrong outpoint fails" {{
    let .Some(t)=kaspa.body.parse_full({hx(he(raw))}) else{{assert false;return}}
    let p={prod}
    p.value+=1
    let .Ok(d)=standard_digest(t,0,p) else{{assert false;return}}
    assert d!={hx(he(first["digest"]))}
    p.key.index+=1
    assert standard_digest(t,0,p) is .Err(.UnsupportedContext)
}}''')
    native=['namespace kaspa.tn10_tx_evidence']+full_body_native+['fn actual_headers()->Vec<kaspa.tn10_bundle.Input>{','    let out:Vec<kaspa.tn10_bundle.Input>=[]']
    for row in headers:
        native.append(f'    out.push(kaspa.tn10_bundle.Input{{id:{hx(he(row["id"]))},preimage:{hx(s["header"](row["header"]))}}})')
    native+=['    move out','}','fn actual_bodies(headers:[kaspa.tn10_bundle.Input])->Vec<Body>{','    let out:Vec<Body>=[]']
    for j,b in ex.items():
        native.append(f'    out.push(Body{{row:{j},header:headers[{j}].preimage.clone(),body:[{",".join(hx(he(z))for z in b["preimages"])}]}})')
    native+=['    move out','}']
    clock=max(int(h['header']['timestamp'])for h in headers)
    lines=['let headers=actual_headers()',f'let .Ok(bundle)=kaspa.tn10_bundle.open_bundle(headers.clone(),{hx(he(BUNDLE_PIN))},{clock}) else{{assert false;return}}',
           'let bodies=actual_bodies(headers)','let .Ok(c)=open_capture(bundle,headers,bodies) else{assert false;return}',
           'let .Ok(s)=summary(c) else{assert false;return}',
           'assert s.bodies==237 && s.transactions==576 && s.ordinary==339 && s.input_refs==1783',
           'assert s.observed_producer_refs==12 && s.missing_producer_refs==1771 && s.past_unknown_refs==0 && s.unique_missing_outpoints==1517 && s.distinct_spender_conflict_outpoints==0',
           'assert !s.authenticated_prestate_available && !s.live_admission_allowed',
           f'assert body_identity_pin(c)=={hx(he(r["body_identity_pin"]))}',
           f'assert requirements_pin(c)==.Ok({hx(he(r["requirements_pin"]))})',
           'let .Ok(m)=missing_requirements(c) else{assert false;return};assert m.len()==1517',
           'let count:u64=0;for x in m{count+=x.consumers.len()};assert count==1771',
           'assert verify_input(c,0,1,0) is .Err(.MissingProducer)',
           'assert verify_input(c,101,1,0) is .Err(.UnknownRow(101))']
    # Each complete actual candidate occurrence has genuine per-input proofs.
    for a in r['complete_signature_diagnostics']:
        j=a['row'];v=f'r{j}'
        lines += [f'let .Ok({v})=diagnose(c,{j},1) else{{assert false;return}}',
                  f'assert {v}.id=={arr(he(a["id"]))} && {v}.gate==Gate.AwaitingAuthenticatedAcceptedPast && {v}.signatures.len()==2 && {v}.needs.len()==2',
                  f'let .Some(e{j})={v}.economics else{{assert false;return}};assert e{j}.fee==317600 && e{j}.computed_storage=={a["storage"]} && e{j}.declared_storage=={a["storage"]} && e{j}.all_digests_cross_checked',
                  f'assert !{v}.authenticated_prestate_available && !{v}.coinbase_maturity_verified && !{v}.sequence_context_verified && !{v}.historical_context_authenticated && !{v}.live_admission_allowed',
                  f'assert {v}.required_accepted_past_root=={hx(he(headers[j]["header"]["utxoCommitment"]))}']
        for n,p in enumerate(a['proofs']):
            src=p['need']['source'];lines += [f'assert {v}.signatures[{n}].digest=={hx(he(p["digest"]))} && {v}.signatures[{n}].source.row=={src["row"]} && {v}.signatures[{n}].source.ordinal=={src["ordinal"]} && {v}.signatures[{n}].value=={p["value"]}u64',
                f'assert {v}.signatures[{n}].produced_output_verified && {v}.signatures[{n}].observed_strict_ancestor && !{v}.signatures[{n}].unspent_membership_verified && !{v}.signatures[{n}].accepting_daa_available']
    for p in [p for p in unique if p['need']['consumer']['row']in(62,99)]:
        who=p['need']['consumer'];src=p['need']['source'];j=who['row'];k=who['ordinal']
        lines += [f'let .Ok(r{j})=diagnose(c,{j},{k}) else{{assert false;return}}',
                   f'assert r{j}.gate==Gate.AwaitingProducerOutputs && r{j}.economics.is_none() && r{j}.signatures.len()==1',
                   f'assert r{j}.signatures[0].digest=={hx(he(p["digest"]))} && r{j}.signatures[0].source.row=={src["row"]} && !r{j}.live_admission_allowed']
    lines += ['let bad=bodies[0].clone();bad.body[0][0]=bad.body[0][0]^1','assert open_capture(bundle,headers,[bad]) is .Err(.MalformedBody(0))',
              'assert open_capture(bundle,headers,[bodies[0].clone(),bodies[0].clone()]) is .Err(.DuplicateRow(0))']
    native+=['test "native exact 237 public TN10 bodies and genuine captured multi input signatures" {','    '+'\n    '.join(lines),'}']
    for n,data in [('public_diagnostic_tests.blood','\n'.join(vm)+'\n'),('native-full-tests.blood.native','\n'.join(native)+'\n'),('source-receipt.json',json.dumps(dict(source_projection_sha256=hashlib.sha256((HERE/'public-body-source.json').read_bytes()).hexdigest(),**r),indent=2)+'\n')]:write_exact(n,data)
    print('complete',[(a['row'],a['fee'],a['storage'])for a in r['complete_signature_diagnostics']],'summary',r['summary'],'body pin',r['body_identity_pin'],'requirements pin',r['requirements_pin'])
if __name__=='__main__':main()
