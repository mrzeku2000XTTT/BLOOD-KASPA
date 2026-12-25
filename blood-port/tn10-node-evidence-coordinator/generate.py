#!/usr/bin/env python3
"""Emit bounded original TN10 coordinator test inputs; no network or signing.
Source canonical body/requirement/signature and fixed relay witnesses were
independently checked by the pinned prior adapters, which are imported
rather than reimplementing their crypto in this coordinator."""
from pathlib import Path
import argparse,json,hashlib,gzip,runpy,collections
H=Path(__file__).resolve().parent;P=H.parent
T=P/'tn10-transaction-evidence';R=P/'tn10-frontier-relay-intake'
A=P/'tn10-header-bundle-context'
source=json.loads((T/'public-body-source.json').read_text())
proof=json.loads((T/'source-receipt.json').read_text())
relay=json.loads((R/'source-receipt.json').read_text())
header=json.load(gzip.open(A/'public-header-bundle.json.gz','rt'))
ref=runpy.run_path(str(P/'cli-replay/smoke_same_block.py'),run_name='node_coordinator_reference')
ref['check']()
rows=header['rows'];bodies={x['row']:x for x in source['exact_bodies']}
chosen=[0,1,2,6,7,8,21,26,27,30,37,62,65,99]
HDR_SHA=hashlib.sha256((A/'public-header-bundle.json.gz').read_bytes()).hexdigest()
BODY_SHA=hashlib.sha256((T/'public-body-source.json').read_bytes()).hexdigest()
assert BODY_SHA==proof['source_projection_sha256']
assert source['original_batch_sha256']==header['original_batch_sha256']==relay['original_batch_sha256']
def h(x):return bytes.fromhex(x)
def le(n,w=8):return n.to_bytes(w,'little')
def pre(i):return ref['header'](rows[i]['header'])
def pin(ids):
    o=b'KBTN1001'+le(len(ids))
    for i in ids:
        p=pre(i);id=h(rows[i]['id'])
        assert hashlib.blake2b(p,key=b'BlockHash',digest_size=32).digest()==id
        o+=id+le(len(p))+p
    return hashlib.sha256(o).hexdigest()
fullpin=pin(list(range(251)))
assert fullpin==source['header_bundle_pin']
for ids in [[8],[7,8]]:assert pin(ids)==relay['source_pins'][','.join(map(str,ids))]
req=[x for x in proof['requirements']if x['consumer']['row']in chosen]
assert all(x['source'] is None or x['source']['row']in chosen for x in req)
p1=b'KBTN10TX1'+le(len(req))
for n in req:
    c=n['consumer'];o=n['outpoint'];s=n['source']
    p1+=le(c['row'])+le(c['ordinal'])+le(c['input'])+h(c['txid'])+h(c['full_hash'])+h(o['id'])+le(o['index'],4)+bytes([n['status']])
    p1+=le((1<<64)-1)*2 if s is None else le(s['row'])+le(s['ordinal'])
p2=b'KBTN10BODY1'+le(sum(len(bodies[i]['preimages'])for i in chosen))
digests=[]
for i in chosen:
    b=bodies[i];assert b['id']==rows[i]['id']
    for k,(tid,ful,raw)in enumerate(zip(b['transaction_ids'],b['full_hashes'],b['preimages'],strict=True)):
        assert hashlib.blake2b(h(raw),key=b'TransactionHash',digest_size=32).hexdigest()==ful
        p2+=le(i)+le(k)+h(tid)+h(ful)
    d=b'BTN10BODY1'+h(b['id'])+le(len(b['preimages']))+b''.join(le(len(h(p)))+h(p)for p in b['preimages'])
    digests.append(hashlib.sha256(d).hexdigest())
signature=[x for x in proof['signature_proofs'] if x['need']['consumer']['row']in chosen]
complete=proof['complete_signature_diagnostics']
assert len(signature)==12 and len(complete)==5
groups=collections.defaultdict(list)
for x in signature:
    c=x['need']['consumer'];groups[(c['row'],c['ordinal'])].append(x)
expected=dict(rows=chosen,bodies=len(chosen),txs=sum(len(bodies[i]['preimages'])for i in chosen),
 refs=len(req),observed=sum(x['status']==1 for x in req),missing=sum(x['status']==0 for x in req),
 unknown=sum(x['status']==2 for x in req),unique_missing=len({(x['outpoint']['id'],x['outpoint']['index'])for x in req if x['status']!=1}),
 requirements_pin=hashlib.sha256(p1).hexdigest(),body_identity_pin=hashlib.sha256(p2).hexdigest(),
 body_digests=dict(zip(map(str,chosen),digests)),complete=complete,signature_proofs=signature)
assert expected['refs']==381 and expected['observed']==12 and expected['missing']==369 and expected['unique_missing']==321
receipt=json.loads((A/'source-receipt.json').read_text())['fixtures']['actual_full']['reports']
for d in complete:
    i=d['row'];sp=receipt[i]['nums']['sp'];j=next(j for j,r in enumerate(rows) if r['id']==sp)
    d['own_declared_root']=rows[i]['header']['utxoCommitment'];d['conditional_selected_parent']=j
    d['selected_parent_declared_root']=rows[j]['header']['utxoCommitment']
manifest=dict(scope='Bounded current TN10 original fixed-proof, isolated body and observed producer diagnostics; candidate catalog only, no current active state',
 original_batch_sha256=header['original_batch_sha256'],header_sha256=HDR_SHA,body_sha256=BODY_SHA,
 tx_receipt_sha256=hashlib.sha256((T/'source-receipt.json').read_bytes()).hexdigest(),relay_receipt_sha256=hashlib.sha256((R/'source-receipt.json').read_bytes()).hexdigest(),
 full_bundle_pin=fullpin,original_exact_bodies=237,selected=expected,
 relay_source=dict(old_rows=[8],new_rows=[7,8],old_pin=pin([8]),expanded_pin=pin([7,8]),
    old_route=400,next_route=401,good_response_sha256=relay['wire']['good7']['sha256']))
def q(s):return 'unhex(b"'+s+'")'
def arr(xs):return '['+','.join(map(str,xs))+']'
def inrow(i):return f'input({q(rows[i]["id"])},{q(pre(i).hex())})'
small='''namespace kaspa.tn10_node_evidence
fn unhex(s:[u8])->Vec<u8>{let a:Vec<u8>=[];for i in 0..s.len()/2{let x=s[i*2];let y=s[i*2+1];a.push((if x>=97{x-87}else{x-48})*16+(if y>=97{y-87}else{y-48}))};move a}
fn input(id:Vec<u8>,pre:Vec<u8>)->kaspa.tn10_bundle.Input{kaspa.tn10_bundle.Input{id:id.clone(),preimage:pre.clone()}}
'''
for name,ids in [('one8',[8]),('pair78',[7,8])]:
    small+=f'fn {name}()->Vec<kaspa.tn10_bundle.Input>{{[{",".join(inrow(i)for i in ids)}]}}\n'
    small+=f'fn {name}_pin()->Vec<u8>{{{q(pin(ids))}}}\n'
for i in [6,7,8]:
    small+=f'fn body{i}()->Vec<Vec<u8>>{{[{",".join(q(x)for x in bodies[i]["preimages"])}]}}\n'
# Existing relay generator produces exact offline reconstructed response
# wire fixtures; extract function verbatim, verify against independent
# previous SHA. We don't synthesize routes or new proof witnesses.
fixture=(R/'oracle_tests.blood').read_text()
native=(R/'native_full_tests.blood').read_text()
import re
for name in ['good7','wrong6','bad_root7','good6_next']:
    line=next((l for l in (fixture+'\n'+native).splitlines()if l.startswith(f'fn {name}()')),None)
    assert line
    hx=re.search(r'b"([a-f0-9]+)"',line).group(1)
    assert hashlib.sha256(h(hx)).hexdigest()==relay['wire'][name]['sha256']
    small+=line+'\n'
full='namespace kaspa.tn10_node_evidence\n'
full+='fn full_inputs()->Vec<kaspa.tn10_bundle.Input>{let v:Vec<kaspa.tn10_bundle.Input>=[]\n'
for i in range(251):full+=f'v.push({inrow(i)})\n'
full+='move v}\n'
full+='fn full_pin()->Vec<u8>{'+q(fullpin)+'}\n'
full+='fn chosen_rows()->Vec<u64>{'+arr(chosen)+'}\n'
for i in chosen:
    if i not in [6,7,8]:
        full+=f'fn body{i}()->Vec<Vec<u8>>{{[{",".join(q(x)for x in bodies[i]["preimages"])}]}}\n'
full+='fn body_for(r:u64)->Option<Vec<Vec<u8>>>{\n'
for i in chosen:full+=f' if r=={i}{{return .Some(body{i}())}}\n'
full+='.None}\n'
full+='fn digest_for(r:u64)->Option<Vec<u8>>{\n'
for i,di in zip(chosen,digests):full+=f' if r=={i}{{return .Some({q(di)})}}\n'
full+='.None}\n'
full+='fn expected_pins(s:JoinedSummary)->bool{ s.requirements_pin=='+q(expected['requirements_pin'])+'&&s.body_identity_pin=='+q(expected['body_identity_pin'])+'}\n'
full+='fn check_signature_case(d:TxDiagnostic)->bool{\n'
for (i,j),ss in groups.items():
    full+=f' if d.block.row=={i}&&d.transaction.ordinal=={j}{{\n'
    full+=f'  if d.transaction.signatures.len()!={len(ss)}||d.transaction.required_accepted_past_root!={q(rows[i]["header"]["utxoCommitment"])}{{return false}}\n'
    for k,x in enumerate(ss):
        c=x['need']['consumer'];o=x['need']['outpoint'];u=x['need']['source'];sp=f'd.transaction.signatures[{k}]'
        full+=f'  let p={sp};if p.consumer.input!={c["input"]}||p.consumer.txid!={q(c["txid"])}||p.consumer.full_hash!={q(c["full_hash"])}||p.outpoint.id!={q(o["id"])}||p.outpoint.index!={o["index"]}||p.source.row!={u["row"]}||p.source.ordinal!={u["ordinal"]}||p.source.block_id!={q(u["block_id"])}||p.source.full_hash!={q(u["full_hash"])}||p.digest!={q(x["digest"])}||p.value!={x["value"]}||p.script!={q(x["script"])}{{return false}}\n'
    if any(x['row']==i and x['ordinal']==j for x in complete):
        x=next(x for x in complete if x['row']==i and x['ordinal']==j)
        full+=f'  let .Some(e)=d.transaction.economics else{{return false}}\n  let .Some(parent)=d.selected_parent else{{return false}}\n  return e.fee=={x["fee"]}&&e.computed_storage=={x["storage"]}&&e.declared_storage=={x["storage"]}&&e.all_digests_cross_checked&&d.transaction.gate==.AwaitingAuthenticatedAcceptedPast&&parent.row=={x["conditional_selected_parent"]}&&parent.declared_utxo=={q(x["selected_parent_declared_root"])}&&!parent.predecessor_authenticated\n'
    else:
        full+='  return d.transaction.economics.is_none()&&d.transaction.gate==.AwaitingProducerOutputs\n'
    full+=' }\n'
full+=' false}\n'
full+='fn signature_cases()->Vec<(u64,u64)>{['+','.join(f'({i}u64,{j}u64)'for i,j in groups)+']}\n'
# Update/check the compact receipt; generated large source is temporary only.
parser=argparse.ArgumentParser();parser.add_argument('--check',action='store_true');parser.add_argument('--emit',type=Path);o=parser.parse_args()
m=H/'fixture-manifest.json';encoded=json.dumps(manifest,indent=2)+'\n'
if o.check:assert m.read_text()==encoded
else:m.write_text(encoded)
if o.emit:
    o.emit.mkdir(parents=True,exist_ok=True)
    (o.emit/'small_fixture.blood').write_text(small)
    (o.emit/'full_fixture.blood').write_text(full)
print('Actual251 original headers,',expected['bodies'],'selected full bodies',expected['txs'],'transactions',expected['refs'],'refs/12 known/321 unique missing; five complete source proofs still blocked')
