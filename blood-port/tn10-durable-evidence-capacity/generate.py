#!/usr/bin/env python3
"""Independent extension of exact old 32-source oracle: original canonical
bodies, unchanged previous event/catalog encodings, newly expected receipts.
No runtime native output is an input to the oracle.
"""
import argparse,hashlib,json,runpy,sys
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;A=P/'tn10-public-capture32-adapter'
sha=lambda b:hashlib.sha256(b).digest();le=lambda n,w=8:int(n).to_bytes(w,'little')
BASE_MANIFEST='fea94c32692fbd851e2b320c4da67f5ce8a5c57bd4dc9cae55989c0f04222159'
BASE_GENERATOR=sha((A/'generate.py').read_bytes()).hex()
assert sha((A/'fixture-manifest.json').read_bytes()).hex()==BASE_MANIFEST
assert BASE_GENERATOR=='5545433ad9a9a36219cb90efa240e740dcb70c81a3370270f6bcaf21c8563a81'
sys.dont_write_bytecode=True
p=argparse.ArgumentParser();p.add_argument('--record',action='store_true');p.add_argument('--emit',type=Path);opt=p.parse_args()
old=sys.argv;sys.argv=[str(A/'generate.py'),'--check'];d=runpy.run_path(str(A/'generate.py'),run_name='previous_independent_oracle');sys.argv=old
m=json.loads((A/'fixture-manifest.json').read_text());assert d['manifest']==m
initial=d['initial'];holes=d['holes'];order=[31]+[i for i in initial if i!=31];assert len(order)==14
ids=d['ids'];raw=d['raw'];body_rows=d['body_rows'];body_ref=d['body_ref'];weight=d['weight'];obj=d['obj'];catalog=d['catalog'];mux=d['mux'];ev=d['ev'];source=d['source'];pins=d['pins'];pools=d['pools'];zero=d['zero']
items=d['items'].copy();catpin=d['catpin'];prev=d['prev'];catrev=d['catrev'];events=[x[0]for x in d['entries']];assert len(items)==64 and catrev==19 and len(events)==20
assert prev.hex()==m['generations'][-1]['generation']and catpin.hex()==m['generations'][-1]['catalog']
# All newly delivered bodies must pass the same independent isolation
# bounds and structural rules; exact original IDs and full-hash root came
# from frozen producer's body(i), never from the expanded Blood engine.
for i in order:
    txs=body_rows[i][1];assert len(txs)<=128 and txs[0]['subnetworkId']==body_ref['CB']
    assert all(t['subnetworkId']==body_ref['NATIVE']for t in txs[1:]);assert all(x<=y for x,y in zip(body_ref['sums'](txs),(500000,1000000,500000)))
    own={body_ref['txid'](t).hex():len(t['outputs'])for t in txs};assert len(own)==len(txs);points=set()
    for t in txs[1:]:
        assert t['inputs'] and len(t['inputs'])<=128 and len(t['outputs'])<=128
        for x in t['inputs']:
            q=x['previousOutpoint'];pt=(q['transactionId'],q['index']);assert pt not in points and not(pt[0]in own and pt[1]<own[pt[0]]);points.add(pt)
k=1;target=31;rs=d['end'];high=rs[-1][0];bodies=set(holes);recs=[];files={}
source_pin,checkpoint,ctx,missing=d['a']['checkpoint']([raw[i]for i in pools[k]],ids[target].hex());cpin=sha(checkpoint)
assert source_pin==pins[k]and cpin.hex()==m['generations'][-1]['checkpoint_pin']
for rid,i in enumerate(order):
    rows=body_rows[i][0];payload=le(pools[k].index(i))+le(len(rows),2)+b''.join(le(len(x),4)+x for x in rows)
    datafile=b'KBNBODY1'+payload[8:];filename=f'body{i}.bin';files[filename]=datafile
    key,entry=obj(k,i,2);assert key not in items;items[key]=entry
    assert i not in bodies;bodies.add(i);events.append(ev(2,payload));catrev+=1;catpin=catalog(items,catrev,catpin)
    refs=sum(weight[i]for i in bodies);rev=20+rid
    state=b'KBSYEV01'+source_pin+ids[target]+cpin+le(high,4)+le(0,2)+le(pools[k].index(target),2)+le(len(pools[k]),2)+le(ctx['links'],2)+ids[pools[k][ctx['anchor']]]
    state+=le(ctx['daa_deficit'])+le(ctx['min_deficit'])+le(ctx['pmt_deficit'])+le(len(bodies),2)+le(len(bodies),2)+le(refs)+le(len(rs),2)
    state+=b''.join(le(r,4)+q+b'\0'for r,q in rs)+le(len(checkpoint),4)+checkpoint
    tape=b'KBSYNCT1'+le(len(events),2)+b''.join(events)
    gen=b'KBSYNC01'+le(rev)+prev+catpin+le(len(items),2)+le(len(tape),4)+le(len(state),4)+tape+state;gen+=sha(gen);prev=sha(gen)
    mp=mux(k,cpin,rs,[],high,len(events))
    entry_digest=entry[77:109].hex();assert len(entry)==113
    recs.append(dict(row=i,id=ids[i].hex(),body_file=filename,body_sha256=sha(datafile).hex(),tx_count=len(rows),input_refs_added=weight[i],revision=rev,
        previous_generation=(m['generations'][-1]['generation']if rid==0 else recs[-1]['generation']),generation=prev.hex(),catalog=catpin.hex(),checkpoint_pin=cpin.hex(),source_pin=source_pin.hex(),
        candidate_object=entry_digest,candidate_count=len(items),isolated_bodies=len(bodies),input_refs=refs,event_count=len(events),catalog_revision=catrev,tape_sha256=sha(tape).hex(),phase_evidence=sha(state).hex(),
        closure_pin=mp['closure_pin'],phase_pin=mp['phase_pin'],external_direct=mp['direct'],external_higher=mp['higher'],declared_pruning=mp['pruning'],high_water=high))
assert len(items)==78 and len(bodies)==32 and len(events)==34 and len(recs)==14
out=dict(scope='Extends exact actual 32-source orphan/current candidate evidence only (not admitted). All additional bodies original canonical source; no new route or active UTXO authority.',base_manifest_sha256=BASE_MANIFEST,base_generator_sha256=BASE_GENERATOR,base=m['generations'][-1],source_roster=m['files']['expanded32.roster'],new_caps=dict(candidates=128,events=128,source_rows=32),generations=recs)
s=json.dumps(out,indent=2,sort_keys=True)+'\n';f=H/'oracle.json'
if opt.record:f.write_text(s)
else:assert f.read_text()==s
if opt.emit:
    opt.emit.mkdir(parents=True,exist_ok=True)
    for n,b in files.items():(opt.emit/n).write_bytes(b)
print('Independent original body extension:',len(recs),'bodies, exact candidate65',recs[0]['generation'],recs[0]['catalog'],'final',len(items),'evidence',len(bodies),'isolated',recs[-1]['input_refs'],'refs',recs[-1]['generation'],recs[-1]['catalog'],flush=True)
