"""Independent exact configured genesis artifact and current import-review receipts.
No new capture/proof/accepted state. Read immutable prior native source records.
"""
import argparse,gzip,hashlib,json,zlib
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent
sha=lambda b:hashlib.sha256(b).digest()
hx=bytes.fromhex
le=lambda n,w=8:int(n).to_bytes(w,'little')
startup=json.loads((P/'tn10-node-startup/oracle.json').read_text())
proof=json.loads((P/'full-window-history-authority/source-receipt.json').read_text())['tn10_genesis_proof_pin']
window=json.loads((P/'tn10-window-checkpoint/source-receipt.json').read_text())['fixtures']['tn10-genesis']['checkpoint_sha256']
cap=json.loads((P/'node-p2p-rpc-checkpoint-loopback/VERIFICATION.json').read_text())['cases'][0]['actual_capture']
capture=[hx(x['wire_hex'])for x in cap]
assert len(capture)==4
assert sha(b'KBLSTA01'+b''.join(le(len(x))+x for x in capture)).hex()==startup['capture_pin']
def var(b,p):
    n=0;s=0
    while p<len(b)and s<70:
        x=b[p];p+=1;n|=(x&127)<<s
        if x<128:return n,p
        s+=7
    raise ValueError('varint')
def fields(b):
    p=0;out={}
    while p<len(b):
        t,p=var(b,p);assert t>>3 not in out
        if t&7==2:n,p=var(b,p);assert n<=len(b)-p;out[t>>3]=b[p:p+n];p+=n
        elif t&7==0:out[t>>3],p=var(b,p)
        else:raise ValueError('unexpected wire type')
    return out
env=fields(capture[2]);assert env[101]==23
block=env[13]
# First original BlockMessage header field; transaction fields repeated.
t,p=var(block,0);assert t==10;n,p=var(block,p);header=block[p:p+n];assert len(header)==n
gen=hx('f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370')
root=hx('544eb3142c000f0ad2c76ac41f4222abbababed830eeafee4b6dc56b52d5cac0')
image=b'KBP10DB!'+bytes([1])+le(0)+le(0,4);image+=le(zlib.crc32(image),4)
artifact=b'KBPPRN01'+bytes([1])+le(len(header),4)+le(0,4)+le(len(image),4)+header+image;artifact+=le(zlib.crc32(artifact),4)
local=dict(genesis=gen.hex(),root=root.hex(),capture_pin=startup['capture_pin'],local_image_pin=startup['genesis_image_sha256'],comparison_pin=startup['genesis_proof_pin'],
    full_window_pin=proof,genesis_window_pin=window,header_wire_pin=sha(header).hex(),artifact_pin=sha(artifact).hex(),physical_image_pin=sha(image).hex(),
    artifact_bytes=len(artifact),physical_image_bytes=len(image))
localpin=sha(b'KBLCST01'+b''.join(hx(local[k])for k in ['genesis','root','capture_pin','local_image_pin','comparison_pin','full_window_pin','genesis_window_pin','header_wire_pin','artifact_pin','physical_image_pin'])+le(0)+bytes([1,1,1,0,0]))
local['review_pin']=localpin.hex()
PINS={24:'124ab3892e7152b8487da46ff45248264e6f9f65980ececbf05f5c84c5b9ef47',32:'fea94c32692fbd851e2b320c4da67f5ce8a5c57bd4dc9cae55989c0f04222159'}
raw=json.loads(gzip.decompress((P/'tn10-header-bundle-context/public-header-bundle.json.gz').read_bytes()))['rows']
def pre(i):
    r=raw[i];h=r['header'];b=le(h['version'],2)+le(len(h['parents']))
    for p in h['parents']:b+=le(len(p['parentHashes']))+b''.join(hx(x)for x in p['parentHashes'])
    b+=b''.join(hx(h[k])for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'))
    b+=le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])
    w=int(h['blueWork'],16).to_bytes(24,'big').lstrip(b'\0');b+=le(len(w))+w+hx(h['pruningPoint'])
    assert hashlib.blake2b(b,key=b'BlockHash',digest_size=32).hexdigest()==r['id']
    return b
def lit(b):return 'unhex(b"'+b.hex()+'")'
records=[];sources={}
for n in (24,32):
    f=P/f'tn10-public-capture{n}-adapter/fixture-manifest.json';data=f.read_bytes();assert sha(data).hex()==PINS[n]
    m=json.loads(data);s=m['generations'][-1];i=m['target_row'];h=raw[i]['header'];assert raw[i]['id']==m['target_id']
    d=dict(profile=n,source_pin=s['source_pin'],generation=s['generation'],catalogue=s['catalog'],checkpoint_pin=s['checkpoint_pin'],target=m['target_id'],
        declared_pruning=h['pruningPoint'],declared_accepted_past_root=h['utxoCommitment'],declared_sequence=h['acceptedIdMerkleRoot'],
        row=s['source_rows'].index(i),visible_count=s['source_count'],evidence_count=s['count'],staged=s['staged'],high_water=s['high_water'],input_refs=s['input_refs'],
        body_isolated=(n==24),missing_authenticated_direct=[x for x in h['parents'][0]['parentHashes']if x!=gen.hex()],
        producer_manifest=PINS[n],pruning_header_in_source=h['pruningPoint']in [raw[j]['id']for j in s['source_rows']],isolated_bodies=s['isolated_bodies'])
    assert d['declared_pruning']!=gen.hex() and not d['pruning_header_in_source'] and d['declared_accepted_past_root']!=root.hex()
    d['review_pin']=sha(b'KBCIP001'+localpin+b''.join(hx(d[k])for k in ['source_pin','generation','catalogue','checkpoint_pin','target','declared_pruning','declared_accepted_past_root','declared_sequence'])+
        b''.join(le(d[k])for k in ['row','visible_count','evidence_count','staged','high_water','input_refs'])+bytes([d['body_isolated']])+le(len(d['missing_authenticated_direct']))+
        b''.join(hx(x)for x in d['missing_authenticated_direct'])+bytes([1,1,0,0,0,0,0,0,0,0,0])).hex()
    records.append(d);sources[n]=m['pools']
manifest=dict(scope='Exact known local configured TN10 genesis proof+empty state review only; actual persisted observed current evidence, no current authority.',local=local,current=records)
p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--source',type=Path);a=p.parse_args()
text=json.dumps(manifest,indent=2)+'\n'
if a.check:assert (H/'oracle.json').read_text()==text
else:(H/'oracle.json').write_text(text)
if a.source:
    out='namespace kaspa.tn10_import_fixture\npriv fn unhex(s:[u8])->Vec<u8>{let a:Vec<u8>=[];for i in 0..s.len()/2{let x=s[2*i];let z=s[2*i+1];a.push(((if x<=57{x-48}else{x-87})<<4)|(if z<=57{z-48}else{z-87}))};move a}\n'
    for k,v in local.items():
        if isinstance(v,str):out+=f'priv fn expected_{k}()->Vec<u8>{{{lit(hx(v))}}}\n'
    for n,pools in sources.items():
        for k,q in enumerate(pools):
            out+=f'priv fn pool{n}_{k}_pin()->Vec<u8>{{{lit(hx(q["pin"]))}}}\n'
            out+=f'priv fn pool{n}_{k}()->Vec<kaspa.tn10_bundle.Input>{{['+','.join(f'kaspa.tn10_bundle.Input{{id:{lit(hx(raw[i]["id"]))},preimage:{lit(pre(i))}}}'for i in q['rows'])+']}\n'
    for k in ['source_pin','generation','catalogue','checkpoint_pin','target','declared_pruning','declared_accepted_past_root','declared_sequence','review_pin']:
        out+=f'priv fn current_{k}()->Vec<Vec<u8>>{{['+','.join(lit(hx(d[k]))for d in records)+']}\n'
    for k in ['row','visible_count','evidence_count','staged','high_water','input_refs','isolated_bodies']:
        out+=f'priv fn current_{k}()->Vec<u64>{{['+','.join(str(d[k])for d in records)+']}\n'
    out+='priv fn current_missing()->Vec<Vec<Vec<u8>>>{['+','.join('['+','.join(lit(hx(x))for x in d['missing_authenticated_direct'])+']'for d in records)+']}\n'
    (a.source/'oracle.blood').write_text(out)
print('Exact local configured genesis canonical artifact',local['artifact_pin'],len(artifact),'review',local['review_pin'])
print('Current no-authority reviews',[(x['profile'],x['target'][:12],x['review_pin'])for x in records])
