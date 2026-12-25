"""Independent original-header set oracle; no Blood calls, no network/PoW search."""
from pathlib import Path
import hashlib,json,gzip,subprocess,sys
H=Path(__file__).resolve().parent; P=H.parent; ROOT=P.parent
sha=lambda b:hashlib.sha256(b).digest(); le=lambda n:int(n).to_bytes(8,'little'); hx=bytes.fromhex
nums=lambda a:le(len(a))+b''.join(map(le,a))
S=P/'scalable-pruning-proof-context'
subprocess.run([sys.executable,str(S/'materialize.py')],check=True)
b=(S/'archive-source.bin').read_bytes()
assert sha(b).hex()=='27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2'
assert b[:8]==b'KBSPS001'; n=int.from_bytes(b[8:16],'little'); assert n==3056
ids=[]; levels=[]; raw=[];p=16
for _ in range(n):
    ids.append(b[p:p+32]);levels.append(b[p+32]);k=int.from_bytes(b[p+33:p+37],'little');p+=37
    raw.append(b[p:p+k]);p+=k
assert p==len(b)
assert all(hashlib.blake2b(r,key=b'BlockHash',digest_size=32).digest()==i for r,i in zip(raw,ids))
src=ROOT/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
with gzip.open(src,'rt') as f:
    cfg=json.loads(next(f)); heads=[json.loads(next(f))['header'] for _ in range(1053)]
assert cfg['skip_proof_of_work'] and cfg['max_block_level']==254 and cfg['pruning_proof_m']==16 and cfg['blockrate']['ghostdag_k']==20
assert all(hx(h['hash'])==ids[j] for j,h in enumerate(heads))
index={x:i for i,x in enumerate(ids)}
pars=[[[index[hx(x)]for x in l]for l in h['parentsByLevel']]for h in heads]
glob=[int(h['blueWork'],16) for h in heads];key=lambda j:(glob[j],ids[j])
def target(bits):
    n=bits&0xffffff;e=bits>>24
    return n>>(8*(3-e)) if e<=3 else n<<(8*(e-3))
own=[(1<<256)//(target(h['bits'])+1) for h in heads]
def parents(i,l=0):return pars[i][l]if l<len(pars[i])else([0]if i else[])
def ancestry(i,l=0):
    seen=set();todo=[i]
    while todo:
        j=todo.pop()
        if j in seen:continue
        seen.add(j);todo.extend(parents(j,l))
    return seen
def rosters(point,ordered_wire):
    rows=[]
    for l in range(255):
        if ordered_wire:
            tip=point if levels[point]>=l else max(parents(point,l),key=key)
            rr=sorted(ancestry(tip,l),key=key)
        else:rr=sorted(j for j in ancestry(point)if levels[j]>=l)
        rows.append(rr)
    return rows
def geometry(point,wire):
    out=[]
    for l,rr in enumerate(rosters(point,wire)):
        past={};records={};ctx={}
        rank=lambda j:(records[j]['work'],ids[j])
        floor=0 if not l else 1<<min(128,l+2)
        for j in rr:
            assert levels[j]>=l
            pp=[p for p in parents(j,l)if p in rr]
            assert all(p in records for p in pp)
            assert all(a not in past[b] for a in pp for b in pp if a!=b)
            pa=set().union(*(past[p] for p in pp));past[j]=pa|{j}
            if not pp:
                assert j==0
                records[j]=dict(row=j,sp=None,blue=[],red=[],score=0,work=0);ctx[j]={};continue
            sp=max(pp,key=rank); c=ctx[sp].copy();c[sp]=0
            blue=[sp];red=[]
            for q in sorted(pa-past[sp],key=rank):
                affected=[x for x in c if x not in past[q] and q not in past[x]]
                if len(blue)>=21 or len(affected)>20 or any(c[x]>=20 for x in affected):red.append(q);continue
                for x in affected:c[x]+=1
                c[q]=len(affected);blue.append(q)
            ctx[j]=c
            records[j]=dict(row=j,sp=sp,blue=blue,red=red,score=len(c),work=records[sp]['work']+sum(max(own[x],floor)for x in blue))
        tip=max(rr,key=rank)
        if wire:assert tip==rr[-1],('wire tip rank',point,l,tip,rr[-1])
        else:rr=[x for x in rr if x!=tip]+[tip]
        assert tip==point if levels[point]>=l else tip in parents(point,l)
        out.append([records[x]for x in rr])
    for l in range(254):
        r=out[l+1];by={x['row']:x for x in r};p=r[-1]
        while p['sp']is not None and p['score']+16>=r[-1]['score']:p=by[p['sp']]
        assert any(x['row']==p['row']for x in out[l])
    return out
def geom_digest(point,rows):
    data=b'KBSPL001'+le(point)+le(len(rows))
    for r in rows:
        data+=le(len(r))
        for v in r:data+=le(v['row'])+le((1<<64)-1 if v['sp']is None else v['sp'])+nums(v['blue'])+nums(v['red'])+le(v['score'])+v['work'].to_bytes(24,'big')
    return sha(data).hex()
def apply(point,levels):
    r=levels[0];by={x['row']:x for x in r}; selected=by[point]['sp']
    context_score=heads[selected]['blueScore']; score=heads[point]['blueScore']
    chain=[];override={};shortcut=None;j=point
    while True:
        chain.append(j);bs=heads[j]['blueScore']
        if shortcut is None and (j==0 or (score>=201 and bs<=score-201)):shortcut=j
        if j==0 or bs+200<=context_score:cut=j;break
        q=by[j]['sp']; assert parents(j)[0]==q;override[j]=q;j=q
    assert shortcut is not None
    d=b'KBSAPL01'+le(point)+le(len(r));past={}
    for j in sorted(by,key=key):
        cand=set().union(*(set(x)for x in pars[j]))
        if j and len(pars[j])<255:cand.add(0)
        maximal=sorted([x for x in cand if not any(x!=y and x in past[y]for y in cand)],key=key,reverse=True)
        assert set(maximal)==set(parents(j))
        sp=override.get(j,maximal[0]if maximal else None);assert sp==by[j]['sp']
        past[j]={j}.union(*(past[x]for x in maximal))
        d+=le(j)+nums(maximal)+le((1<<64)-1 if sp is None else sp)+le(len(past[j])-1)+bytes([int(j in override)])
    seq=hx(heads[shortcut]['acceptedIdMerkleRoot'])
    d+=b''.join(map(le,[selected,cut,shortcut,len(chain),len(override)]))+seq
    return dict(selected=selected,cutoff=cut,shortcut=shortcut,chain=len(chain),overrides=len(override),shortcut_sequence=seq.hex(),layout_digest=sha(d).hex())
def compare(d,c,dr,cr,dp,cp):
    assert heads[dr]['pruningPoint']==ids[dp].hex() and heads[cr]['pruningPoint']==ids[cp].hex()
    for point,relay in [(dp,dr),(cp,cr)]:
        j=relay
        while j!=point and j:j=max(parents(j),key=key)
        assert j==point
    pd=glob[dr]-glob[dp];pc=glob[cr]-glob[cp]
    for l,(dl,cl) in enumerate(zip(d,c)):
        if cl[-1]['score']<32:continue
        dm={x['row']:x for x in dl};cm={x['row']:x for x in cl};p=cl[-1]
        while p['row']not in dm and p['sp']is not None:p=cm[p['sp']]
        if p['row']not in dm:continue
        dd=dl[-1]['work']-dm[p['row']]['work'];cd=cl[-1]['work']-p['work']
        return dict(level=l,common=p['row'],common_id=ids[p['row']].hex(),defender=pd+dd,challenger=pc+cd,superior=pc+cd>pd+dd)
    raise AssertionError
w=json.load(open(P/'archive-pruning-wire-history/source-receipt.json'));u=json.load(open(P/'archive-pruning-wire-utxo-state/source-receipt.json'))
r=rosters(602,True)
assert w['ordered_row_digest']==sha(b''.join(nums(l)for l in r)).hex()
assert w['counts']==list(map(len,r))
c=geometry(602,True);a=apply(602,c); d=geometry(402,False);m=compare(d,c,855,1052,402,602)
out=dict(scope='Original Custom450 archival reconstructed proof geometry, no current authority',source_pin=sha(b).hex(),point_id=ids[602].hex(),geometry=geom_digest(602,c),rows=sum(map(len,c)),level0_score=c[0][-1]['score'],application=a,comparison=m,wire_pin=w['wire_pin'],snapshot_pin=u['wire_pin'],point_root=u['root'],point_sequence=u['sequence'],state_digest=u['state_digest'],state_rows=u['count'],ordered_rows=w['ordered_row_digest'])
assert hx(heads[602]['utxoCommitment']).hex()==u['root'] and hx(heads[602]['acceptedIdMerkleRoot']).hex()==u['sequence']
deps=['archive-pruning-wire-history/authority.blood','archive-pruning-wire-history/source-receipt.json','archive-pruning-wire-utxo-state/snapshot.blood','archive-pruning-wire-utxo-state/source-receipt.json','scalable-pruning-proof-context/context.blood','scalable-pruning-proof-context/coloring.blood','scalable-pruning-proof-context/apply.blood','current-mls-state-gate/mls_gate.blood','current-mls-state-gate/state_gate.blood']
out['source_pins']={f:sha((P/f).read_bytes()).hex()for f in deps}
s='namespace kaspa.archive_wire_scaled_proof\n'
for k in ['source_pin','point_id','geometry','wire_pin','snapshot_pin','point_root','point_sequence','state_digest','ordered_rows']:
    s+='priv fn expected_'+k+'()->Vec<u8>{['+','.join(map(str,hx(out[k])))+']}\n'
for k,v in [('layout',a['layout_digest']),('shortcut_sequence',a['shortcut_sequence']),('common_id',m['common_id'])]:
    s+='priv fn expected_'+k+'()->Vec<u8>{['+','.join(map(str,hx(v)))+']}\n'
for k,v in [('defender_work',m['defender']),('challenger_work',m['challenger'])]:
    s+='priv fn expected_'+k+'()->Vec<u8>{['+','.join(map(str,v.to_bytes(24,'big')))+']}\n'
def emit(f,t):
    if '--check'in sys.argv:assert(H/f).read_text()==t,f
    else:(H/f).write_text(t)
emit('expected.blood',s);emit('source-receipt.json',json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
