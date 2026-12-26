"""Independent bounded full-retained original-DAG descriptor search,
following pinned Rust build.rs conditions. No Blood calls or network."""
from pathlib import Path
import json,sys,hashlib,gzip,subprocess
H=Path(__file__).resolve().parent;P=H.parent;ROOT=P.parent
sha=lambda x:hashlib.sha256(x).hexdigest(); hx=bytes.fromhex; le=lambda n:int(n).to_bytes(8,'little')
S=P/'scalable-pruning-proof-context'
subprocess.run([sys.executable,str(S/'materialize.py')],check=True)
data=(S/'archive-source.bin').read_bytes()
assert sha(data)=='27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2'
ids=[];levels=[];p=16
for j in range(int.from_bytes(data[8:16],'little')):
    i=data[p:p+32];lv=data[p+32];size=int.from_bytes(data[p+33:p+37],'little');p+=37
    raw=data[p:p+size];p+=size
    assert hashlib.blake2b(raw,key=b'BlockHash',digest_size=32).digest()==i
    ids.append(i);levels.append(lv)
assert p==len(data)
src=ROOT/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
with gzip.open(src,'rt')as f:
    cfg=json.loads(next(f));h=[json.loads(next(f))['header']for _ in range(len(ids))]
assert cfg['skip_proof_of_work'] and cfg['max_block_level']==254 and cfg['pruning_proof_m']==16 and cfg['blockrate']['ghostdag_k']==20
assert all(hx(x['hash'])==ids[j]for j,x in enumerate(h))
idx={x:j for j,x in enumerate(ids)};pars=[[list(map(lambda i:idx[hx(i)],l))for l in x['parentsByLevel']]for x in h]
work=[int(x['blueWork'],16)for x in h];score=[x['blueScore']for x in h]
rank=lambda j:(work[j],ids[j])
def target(bits):
    mant=bits&0xffffff;e=bits>>24;return mant>>(8*(3-e))if e<=3 else mant<<(8*(e-3))
own=[(1<<256)//(target(x['bits'])+1)for x in h]
def parents(j,l):return pars[j][l]if l<len(pars[j])else([0]if j else [])
past=[]
for j in range(len(h)):
    ps=parents(j,0);assert all(rank(p)<rank(j)for p in ps)
    m=1<<j
    for p in ps:m|=past[p]
    past.append(m)
def ancestor(a,b):return bool(past[b]>>a&1)
def color(rr,l):
    rec={};pp={};contexts={};floor=0 if not l else 1<<min(128,l+2)
    rrset=set(rr);key=lambda j:(rec[j]['work'],ids[j])
    for j in rr:
        ps=[p for p in parents(j,l)if p in rrset]
        assert all(p in pp for p in ps)
        pa=set().union(*(pp[p]for p in ps));pp[j]=pa|{j}
        if not ps:
            assert j==rr[0]
            rec[j]=dict(row=j,sp=None,blue=[],red=[],score=0,work=0);contexts[j]={};continue
        sp=max(ps,key=key);c=contexts[sp].copy();c[sp]=0;blue=[sp];red=[]
        for q in sorted(pa-pp[sp],key=key):
            affected=[b for b in c if q not in pp[b] and b not in pp[q]]
            if len(blue)>=21 or len(affected)>20 or any(c[b]>=20 for b in affected):red.append(q);continue
            for b in affected:c[b]+=1
            c[q]=len(affected);blue.append(q)
        contexts[j]=c;rec[j]=dict(row=j,sp=sp,blue=blue,red=red,score=len(c),work=rec[sp]['work']+sum(max(own[b],floor)for b in blue))
    return rec
def build(point,relay,prev=None):
    assert hx(h[relay]['pruningPoint'])==ids[point]
    assert ancestor(point,relay)
    r=relay
    while r!=point:r=max(parents(r,0),key=rank);assert r
    out=[];required=None
    for l in range(254,-1,-1):
        previous=None if prev is None else prev[l]
        tip=point if levels[point]>=l else max([p for p in parents(point,l)if previous is None or ancestor(previous['tip'],p)],key=rank)
        req=tip if required is None else required
        if previous:assert ancestor(previous['tip'],tip)
        todo={tip};visited=set();children={};future={};threshold=32;attempts=0;deferred=[];ties=0
        def calc_future(j):
            nonlocal ties
            ps=children.get(j,[])
            if not ps:return 0
            max_size=max(future[p]for p in ps)
            choices=[p for p in ps if future[p]==max_size]
            sizes=[]
            for dom in choices:
                n=future[dom]+1;queue=list(ps);seen={dom}
                while queue:
                    x=queue.pop()
                    if x in seen:continue
                    seen.add(x)
                    if ancestor(dom,x):continue
                    n+=1;queue.extend(children.get(x,[]))
                sizes.append(n)
            if len(choices)>1:ties+=1
            assert len(set(sizes))==1,('dominant child tie changes future size',point,l,j,sizes)
            return sizes[0]
        def attempt(root,path):
            nonlocal attempts
            attempts+=1
            seen={root};todo=[root]
            while todo:
                j=todo.pop()
                for x in children.get(j,[]):
                    if not ancestor(x,tip):continue
                    if x not in seen:seen.add(x);todo.append(x)
            if req not in seen:return None
            rr=sorted(seen,key=rank);assert rr[0]==root and rr[-1]==tip
            col=color(rr,l)
            if root and col[tip]['score']<32:return None
            anchor=tip
            while col[anchor]['score']+16>=col[tip]['score'] and col[anchor]['sp']is not None:anchor=col[anchor]['sp']
            result=dict(level=l,tip=tip,root=root,count=len(rr),required=req,anchor=anchor,score=col[tip]['score'],work=col[tip]['work'],attempts=attempts,root_path=path,ties=ties,rows=rr)
            # Complete per-level coloring digest as well as roster.
            d=b''.join(le(x)+le((1<<64)-1 if col[x]['sp']is None else col[x]['sp'])+le(col[x]['score'])+col[x]['work'].to_bytes(24,'big')+le(len(col[x]['blue']))+b''.join(map(le,col[x]['blue']))+le(len(col[x]['red']))+b''.join(map(le,col[x]['red']))for x in rr)
            result['color_digest']=sha(d)
            return result
        chosen=None
        while todo:
            j=max(todo,key=rank);todo.remove(j)
            if j in visited:continue
            visited.add(j)
            if previous and not ancestor(previous['root'],j):continue
            pp=parents(j,l)
            for p in pp:children.setdefault(p,[]).append(j)
            future[j]=calc_future(j)
            if ancestor(j,req):
                if j==0 or (future[j]>=threshold and max(0,score[tip]-score[j])>=33):
                    chosen=attempt(j,0)
                    if chosen:break
                    threshold=threshold*11//10
                elif future[j]>=32:deferred.append(j)
            todo.update(p for p in pp if p not in visited)
        if not chosen and previous:chosen=attempt(previous['root'],1)
        if not chosen:
            for j in sorted(deferred,key=lambda j:(future[j],ids[j]),reverse=True)[:8]:
                chosen=attempt(j,2)
                if chosen:break
        assert chosen,(point,l)
        out.append(chosen);required=chosen['anchor']
    return out[::-1]
seq=[];prev=None
advances=[];seen={ids[0]}
for relay,row in enumerate(h):
    x=hx(row['pruningPoint'])
    if x==bytes(32)or x in seen:continue
    assert x in idx and idx[x]<relay
    advances.append((idx[x],relay));seen.add(x)
assert advances[:3]==[(206,657),(402,855),(602,1052)]
print("original references",advances)
for point,relay in advances:
    rows=build(point,relay,prev); prev=rows
    # Pin all exact rows, selected context, attempts, coloring.
    digest=b'KBPDES01'+le(point)+le(relay)+le(len(rows))
    for r in rows:
        digest+=b''.join(le(r[k])for k in ['level','tip','root','count','required','anchor','score','attempts','root_path','ties'])+r['work'].to_bytes(24,'big')+le(len(r['rows']))+b''.join(map(le,r['rows']))+hx(r['color_digest'])
    seq.append(dict(point=point,relay=relay,previous=seq[-1]['digest']if seq else None,digest=sha(digest),references=sum(r['count']for r in rows),unique=len({j for r in rows for j in r['rows']}),levels=rows))
    print(point,relay,seq[-1]["digest"],seq[-1]["references"],seq[-1]["unique"],"root0",rows[0]["root"],"count0",rows[0]["count"],"max attempts",max(r["attempts"]for r in rows),"fallbacks",[(r["level"],r["root_path"])for r in rows if r["root_path"]],flush=True)
out=dict(scope='Exact pinned builder mechanics under known complete original retained header-DAG scope, not captured live/pruned store descriptor',source_pin=sha(data),sequence=seq,rust_sources={str(x.relative_to(ROOT)):sha(x.read_bytes())for x in [ROOT/'consensus/src/processes/pruning_proof/build.rs',ROOT/'consensus/src/processes/pruning_proof/mod.rs',ROOT/'consensus/src/processes/ghostdag/ordering.rs',ROOT/'consensus/src/processes/ghostdag/protocol.rs',ROOT/'utils/src/binary_heap.rs']})
out['source_archive_sha256']=sha(src.read_bytes())
out['scalable_sources']={str(x.relative_to(P)):sha(x.read_bytes())for x in (S/'context.blood',S/'apply.blood',S/'coloring.blood',S/'package.blood',S/'source-receipt.json')}
out['actual_progression_total_references']=sum(q['references']for q in seq)
# Compact receipt stores only exact selected metadata and digest; rows remain
# independently regenerated from original source each run.
for q in out['sequence']:
    for r in q['levels']:del r['rows']
    # All high singleton levels have identical metadata except level number.
    # Preserve complete 255-level audit digest plus an exact compact encoding.
    full=q.pop('levels')
    first=next(i for i,r in enumerate(full)if r['count']==1 and all(z['count']==1 for z in full[i:]))
    tail=full[first:]
    unit={k:v for k,v in tail[0].items()if k!='level'}
    assert all({k:v for k,v in r.items()if k!='level'}==unit for r in tail)
    assert unit['tip']==unit['root']==unit['required']==unit['anchor']==0 and unit['count']==1
    q['nontrivial_levels']=full[:first]
    q['singleton_genesis_levels']=dict(first=first,last=254,metadata=unit)
s='namespace kaspa.scalable_proof\n'
for q in seq:
    s+='priv fn descriptor_expected_'+str(q['point'])+'()->Vec<u8>{['+','.join(map(str,hx(q['digest'])))+']}\n'
s+='priv fn descriptor_fixture()->Vec<(u64,u64,u64,u64,Vec<u8>)>{['+','.join('('+str(q["point"])+'u64,'+str(q["relay"])+'u64,'+str(q["references"])+'u64,'+str(q["unique"])+'u64,descriptor_expected_'+str(q["point"])+'())' for q in seq)+']}\n'
def emit(f,t):
    if '--check'in sys.argv:assert(H/f).read_text()==t,f
    else:(H/f).write_text(t)
emit('source-receipt.json',json.dumps(out,separators=(',',':'))+'\n');emit('expected_tests.blood',s)
