#!/usr/bin/env python3
"""Independent original archival row214 two-lane sequence, reward and
signature/root context reference. No signing, nonce changes, network."""
from pathlib import Path
import re, json, struct, hashlib, gzip, runpy, argparse
HERE=Path(__file__).resolve().parent
D=HERE.parent/'genesis-coinbase-archive-extended'
T=HERE.parent/'historical-transaction-acceptance'
ref=D/'generate.py'
e={'__file__':str(ref)}
# Existing independent archived setup/function definitions only.
exec(compile(ref.read_text().split('source=[fixture')[0],str(ref),'exec'),e)
b3,le,he=e['b3'],e['le'],e['he']
dr=json.loads((D/'source-receipt.json').read_text());tr=json.loads((T/'source-receipt.json').read_text())['Custom450']
assert dr['source_sha256']==tr['archive_sha256']==hashlib.sha256(e['P'].read_bytes()).hexdigest()
with gzip.open(e['P'],'rt') as f:
    conf=json.loads(next(f));bs=[json.loads(next(f)) for _ in range(215)]
assert conf==tr['config'] and conf['skip_proof_of_work'] and conf['blockrate']['finality_depth']==200
frames={f['row']:f for f in dr['frames']}
prev=bs[212]['header'];child=bs[214]['header'];sib=bs[211]['header']
ids={b['header']['hash']:i for i,b in enumerate(bs)}
assert [ids[x] for x in child['parentsByLevel'][0]]==[212,211]
dc=dr['child_context']['expected'];assert dc['blues']==dc['eligible']==[212,211] and dc['reds']==dc['non_daa']==[]
assert dr['first_spend_context']['prestate_root']==tr['targets']['212']['root']==prev['utxoCommitment']
assert tr['child']['root']==child['utxoCommitment']
txref=runpy.run_path(str(HERE.parent/'block-body-validation/generate.py'),run_name='body_reference')
source_c,source_t=bs[212]['transactions'];sib_c=bs[211]['transactions'][0];child_c,child_t=bs[214]['transactions']
cbid=txref['txid'](source_c);tid=txref['txid'](source_t);childtid=txref['txid'](child_t)
assert tid.hex()==tr['child']['accepted'][0]['id']
assert childtid.hex()==tr['child']['own'][0]['id']
pseq=he(prev['acceptedIdMerkleRoot']);oldtip=he(frames[212]['sequence']['lane_tip'])
ctx=b3('SeqCommitMergesetContext',le(prev['timestamp'])+le(child['daaScore'])+le(child['blueScore']))
assert ctx.hex()==dc['context_hash']
ck=b3('SeqCommitLaneKey',b'\1'+bytes(19));nk=b3('SeqCommitLaneKey',bytes(20))
ca=b3('SeqCommitActivityLeaf',cbid+le(source_c['version'],2)+le(0,4))
na=b3('SeqCommitActivityLeaf',tid+le(source_t['version'],2)+le(1,4))
ct=b3('SeqCommitLaneTip',oldtip+ck+ca+ctx)
nt=b3('SeqCommitLaneTip',pseq+nk+na+ctx)
cl=b3('SeqCommitActiveLeaf',ct+le(child['blueScore']))
nl=b3('SeqCommitActiveLeaf',nt+le(child['blueScore']))
c=b3('SeqCommitActiveCollapsedNode',ck+cl);n=b3('SeqCommitActiveCollapsedNode',nk+nl)
def node(l,r):return b3('SeqCommitActiveNode',l+r)
def bit(k,i):return bool(k[i//8]&(0x80>>(i%8)))
d=next(i for i in range(256) if bit(ck,i)!=bit(nk,i));assert d==3
lr=node(n,c) if bit(ck,d) else node(c,n)
empties=[bytes(32)]
for _ in range(256):empties.append(node(empties[-1],empties[-1]))
for i in reversed(range(d)):lr=node(empties[255-i],lr) if bit(ck,i) else node(lr,empties[255-i])
shortcut=212
while frames[shortcut]['blue_score']>child['blueScore']-201:shortcut=frames[shortcut]['selected_parent']
sd=he(bs[shortcut]['header']['acceptedIdMerkleRoot'])
assert shortcut==dc['shortcut_row'] and sd.hex()==dc['shortcut_digest']
def pair(a,b):return b3('SeqCommitMerkleBranch',a+b)
payloads=[]
for idx in [212,211]:
    h=bs[idx]['header'];t=bs[idx]['transactions'][0]
    w=he(h['blueWork']).lstrip(b'\0')
    payloads.append(b3('SeqCommitMinerPayloadLeaf',he(h['hash'])+e['env']['vec'](w)+b3('PayloadDigest',he(t['payload']))))
pr=pair(*payloads)
ar=b3('SeqCommitActivityRoot',sd+lr);pd=pair(ctx,pr);sr=pair(ar,pd);sc=pair(pseq,sr)
assert sc.hex()==child['acceptedIdMerkleRoot']
fee=tr['child']['accepted'][0]['fee'];assert fee==1
assert [o['value'] for o in child_c['outputs']]==[44000000000+fee,44000000000]
before=he(prev['utxoCommitment']);mid=he(dr['first_spend_context']['later_acceptance_projection']['acceptance_base_root']);end=he(child['utxoCommitment'])
manifest=dict(archive_sha256=dr['source_sha256'],source=212,child=214,merge=[212,211],skip_pow=True,
    before=before.hex(),after_coinbase=mid.hex(),after=end.hex(),source_ordinary_id=tid.hex(),
    source_signature_digest=tr['child']['accepted'][0]['digest'],child_own_id=childtid.hex(),
    child_own_signature_digest=tr['child']['own'][0]['digest'],source_fee=fee,child_coinbase_payout=[44000000000+fee,44000000000],
    source_count=205,child_count=211,divergence=d,shortcut_row=shortcut,
    sequence={k:v.hex() for k,v in dict(context=ctx,parent=pseq,old_coinbase_tip=oldtip,cb_activity=ca,native_activity=na,
       cb_key=ck,native_key=nk,cb_tip=ct,native_tip=nt,cb_active=cl,native_active=nl,lanes_root=lr,shortcut=sd,
       payload_0=payloads[0],payload_1=payloads[1],payload_root=pr,activity_root=ar,payload_context=pd,state_root=sr,commit=sc).items()})
# Extract previous immutable prefix source constants only (not previous
# tests or private oracle-seam). Same bytes and type qualified.
old=(D/'replay_tests.blood').read_text()
prefix=re.findall(r'^fn row\d+\(\)->SourceBlock \{.*?$',old,re.M)
assert len(prefix)==212
fixture_line=re.search(r'^fn fixtures\(\)->Vec<SourceBlock> \{.*?$',old,re.M).group(0)
def qualify(x):return x.replace('SourceBlock','kaspa.genesis_coinbase_archive.SourceBlock')
txt='// Exact previous independently generated public archive prefix bytes; no synthetic positive authority.\nnamespace kaspa.archive_ordinary\n\n'+'\n'.join(qualify(x) for x in prefix)+'\n'+qualify(fixture_line)+'\n'
def arr(v):return '['+','.join(map(str,v))+']'
child_source=dr['child_context']['source']
txt+='fn child_fixture()->kaspa.genesis_coinbase_archive.SourceBlock{kaspa.genesis_coinbase_archive.SourceBlock{'+','.join(k+':'+arr(he(v)) for k,v in child_source.items())+'}}\n'
# Child context reference ONLY for unit checking local sequence formulas.
# Full native replay derives this context independently by actual code.
def blit(x):return str(x).lower() if isinstance(x,bool) else arr(x) if isinstance(x,list) else arr(he(x)) if isinstance(x,str) else str(x)
target='kaspa.genesis_coinbase_archive.TargetStep{'+','.join(k+':'+blit(v) for k,v in dc['target_step'].items())+'}'
fields=','.join(k+':'+blit(v) for k,v in dc.items() if k!='target_step')
txt+='fn oracle_context()->Option<kaspa.genesis_coinbase_archive.ChildContext>{let .Some(b)=kaspa.peerblockbody.decode_body(child_fixture().body_wire) else{return .None}; .Some(kaspa.genesis_coinbase_archive.ChildContext{'+fields+',target_step:'+target+',current_coinbase:b.transactions[0].clone(),current_unvalidated_ordinary:b.transactions[1].clone()})}\n'
for key,v in manifest['sequence'].items():txt+=f'fn expected_{key}()->Vec<u8>{{{arr(he(v))}}}\n'
for key in ('before','after_coinbase','after','source_ordinary_id','source_signature_digest','child_own_id','child_own_signature_digest'):
    txt+=f'fn expected_{key}()->Vec<u8>{{{arr(he(manifest[key]))}}}\n'
for name in ('child_coinbase_payout',):txt+=f'fn expected_{name}()->Vec<u64>{{{arr(manifest[name])}}}\n'
p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');args=p.parse_args()
for name,data in [('fixtures_tests.blood',txt),('fixture-manifest.json',json.dumps(manifest,indent=2)+'\n')]:
    path=HERE/name
    if args.check:
        if path.read_text()!=data:raise SystemExit('fixture drift '+name)
    else:path.write_text(data)
print('independent two-lane SMT, full KIP21 sequence, exact archive roots/fee and source witnesses verified')
