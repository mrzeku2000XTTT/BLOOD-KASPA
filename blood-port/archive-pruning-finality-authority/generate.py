"""Independent pinned source and exact full-retained selected/pruning oracle."""
from pathlib import Path
import hashlib,gzip,json,sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
ARCHIVE=ROOT/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
ARCHIVE_SHA='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
PIN='2607c4629fe3eddad4e957247c6955358fc96e04'
assert hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()==ARCHIVE_SHA
with gzip.open(ARCHIVE,'rt') as f: params=json.loads(next(f)); rows=[json.loads(next(f))['header'] for _ in range(1200)]
B=params['blockrate'];assert params['skip_proof_of_work'] and (B['finality_depth'],B['pruning_depth'],B['ghostdag_k'],B['mergeset_size_limit'])==(200,450,20,64)
P,F,K=450,200,20
ORIGIN=65535
sha=lambda v:hashlib.sha256(v).digest()
le=lambda n,w=8:n.to_bytes(w,'little')
def encodeh(h):
    levels=h['parentsByLevel'];work=bytes.fromhex(h['blueWork']).lstrip(b'\0')
    return le(h['version'],2)+le(len(levels))+b''.join(le(len(l))+b''.join(bytes.fromhex(x) for x in l) for l in levels)+b''.join(bytes.fromhex(h[k]) for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'))+le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])+le(len(work))+work+bytes.fromhex(h['pruningPoint'])
def blockhash(raw):return hashlib.blake2b(raw,key=b'BlockHash',digest_size=32).digest()
def work(b):
    target=(b&0x7fffff)<<(8*((b>>24)-3));return (1<<256)//(target+1)
def vrows(r):return le(len(r))+b''.join(le(x) for x in r)
def ordkey(j):return (derived[j]['work'],ids[j])
def members(x):
    while x:
        l=x&-x;yield l.bit_length()-1;x^=l
ids=[bytes.fromhex(h['hash']) for h in rows];raw=[encodeh(h) for h in rows];index={i:j for j,i in enumerate(ids)}
assert len(index)==1200
assert all(blockhash(x)==i for x,i in zip(raw,ids))
def source_pin(n):return sha(b'KBPFAU01'+le(n)+b''.join(i+le(len(h))+h for i,h in zip(ids[:n],raw[:n])))
past=[];future=[0]*len(rows);parents=[]
for j,h in enumerate(rows):
    ps=[index[bytes.fromhex(x)] for x in h['parentsByLevel'][0]] if j else []
    assert all(p<j for p in ps)
    p=(1<<j)
    for q in ps:p|=past[q]
    past.append(p);parents.append(ps)
    for q in members(p):future[q]|=1<<j
    for lv in h['parentsByLevel']:
        rr=[index[bytes.fromhex(x)] for x in lv];assert len(rr)==len(set(rr)) and all(v<j and (p>>v)&1 for v in rr)
        assert all(not ((past[x]>>y)&1) for x in rr for y in rr if x!=y)
derived=[];chain=[];epochs=[];new=[];max_anti=0
for j,h in enumerate(rows):
    ps=parents[j]
    if not j:
        sp=ORIGIN;merge=[];score=0;w=0;daa=0;p=0;sample=0;path=[0];ep=[0]
    else:
        sp=max(ps,key=ordkey);assert sp==ps[0]
        before=past[j]^(1<<j)
        # Independent exhaustive pair cardinalities: no incremental anticones.
        # Every ancestor's anticone inside the complete past must be <=K.
        anti=max((before&~(past[x]|future[x])).bit_count() for x in members(before));assert anti<=K;max_anti=max(anti,max_anti)
        merge=[sp]+sorted(members(before&~past[sp]),key=ordkey);assert len(merge)<=K+1
        score=before.bit_count();w=sum(work(rows[x]['bits']) for x in members(before));assert score==derived[sp]['score']+len(merge)
        daa=derived[sp]['daa']+(sum(derived[x]['score']>=max(0,score-64) for x in merge) if sp else 0)
        path=chain[sp]+[j];ep=epochs[sp].copy()
        self_sample=score//F>derived[sp]['score']//F
        if self_sample:ep.append(j)
        # Prior sample list already explicitly enumerated on selected chain.
        sample=epochs[sp][-1]
        conditions=[]
        for q in reversed(epochs[sp]):
            # Upstream sample's POV must have room for ceil(P/F) hops.
            conditions.append(q==0 or score-derived[q]['score']>=P or (self_sample and len(conditions)+1==(P+F-1)//F) or q==derived[sp]['point'])
            if conditions[-1]:p=q;break
        assert bytes.fromhex(h['pruningPoint'])==ids[p]
    assert h['blueScore']==score and int(h['blueWork'],16)==w and h['daaScore']==daa
    derived.append(dict(sp=sp,point=p,sample=sample,score=score,work=w,daa=daa,merge=merge,parents=ps));chain.append(path);epochs.append(ep)
    if j and p!=derived[j-1]['point']:new.append((j,p,score,derived[p]['score']))
def score(j):return derived[j]['score']
def pp(j):return derived[j]['point']
def source_digest(n):
    out=b''
    for j,d in enumerate(derived[:n]):out+=sha(ids[j]+le(d['sp'])+vrows(d['parents'])+vrows(d['merge'])+le(d['score'])+d['work'].to_bytes(24,'big')+le(d['daa'])+le(d['sample'])+le(d['point']))
    return sha(out)
def hist(synced,sink):
    walk=chain[sink];q=[]
    for j in reversed(walk[walk.index(synced)+1:]):
        if not q or q[-1]!=pp(j):q.append(pp(j))
    ix=q.index(synced);tail=q[:ix];q=q[ix:];ans=[]
    while q:
        point=q.pop(0);ans.append(point)
        if point==0:break
        assert q
        if q[-1]!=pp(point):q.append(pp(point))
    assert not q and ans[-1]==0
    return list(reversed(ans)),tail

def segment(pt):
    if not pt:return [0],[],0
    context=score(derived[pt]['sp']);rr=[pt];links=[]
    for j in reversed(chain[pt][:-1]):
        links.extend([rr[-1],j]);rr.append(j)
        if score(j)+F<=context or not j:break
    return rr,links,context

def depth(sp,bs,pt):
    if sp==ORIGIN:return ORIGIN
    if bs<F:return 0
    if bs<score(pt)+F or pt not in chain[sp]:return ORIGIN
    xs=chain[sp];xs=xs[xs.index(pt):];xs=[j for j in xs if score(j)<bs-F]
    return xs[-1] if xs else pt

def finality(cut,sink,pt,history):
    f=depth(sink,score(sink)+1,pt);vf=f if f!=ORIGIN and pt in chain[f] else pt
    vff=depth(derived[vf]['sp'],score(vf),pt)
    known=[x for x in history if x<cut];last=known[-1] if known else ORIGIN
    viol=last==ORIGIN or vff!=ORIGIN and vff not in chain[last]
    return [cut,sink,pt,vf,vff,last,int(viol)]
def vector(v):return '['+','.join(map(str,v))+']'
def lit(v):return 'b"'+v.hex()+'"'
def fixture_body(n,prefix):
    chunks=[]
    for offset in range(0,n,40):
        rs=',\n        '.join('Input{id:unhex('+lit(ids[j])+'),preimage:unhex('+lit(raw[j])+')}' for j in range(offset,min(n,offset+40)))
        chunks.append(f'fn {prefix}_chunk{offset//40}()->Vec<Input>{{[\n        {rs}\n]}}')
    calls=';'.join(f'for x in {prefix}_chunk{j}(){{a.push(x.clone())}}' for j in range(len(chunks)))
    return '\n'.join(chunks)+f'\nfn {prefix}_source()->Vec<Input>{{let a:Vec<Input>=[];{calls};a}}\n'

def expected_tests():
    # Small VM canonical prefix; large native actual 1,200 entire retained graph.
    common='''namespace kaspa.archive_pruning
fn rows_digest(a:Authority)->Vec<u8>{
 let b:Vec<u8>=[]
 for j in 0..count(a){let .Some(r)=at(a,j) else{return []};let v:Vec<u8>=[];put_bytes(mut v,r.id);put64(mut v,r.selected);put_rows(mut v,r.direct);put_rows(mut v,r.merges);put64(mut v,r.score);put_bytes(mut v,r.work);put64(mut v,r.daa);put64(mut v,r.sample);put64(mut v,r.point);put_bytes(mut b,digest(v))};digest(b)
}
'''
    vm=common+fixture_body(32,'small')+f'''test "original canonical prefix"{{
 let .Ok(a)=open_original(small_source()) else{{assert false;return}}
 assert count(a)==32
 assert source(a)==unhex({lit(source_pin(32))})
 assert rows_digest(a)==unhex({lit(source_digest(32))})
 assert chain_ancestor(a,0,31)&&dag_ancestor(a,0,31)
 let .Ok(n)=next_points(a,31,0) else{{assert false;return}};assert n==[]
 assert validate_history(a,0,31,[1]) is .Err(.WrongPointed)
 let .Ok(h)=validate_history(a,0,31,[0]) else{{assert false;return}}
 assert history_points(h)==[0]&&future_points(h)==[]
 let .Ok(s)=validate_segment(a,h,[0],[]) else{{assert false;return}}
 assert segment_rows(s)==[0]&&segment_links(s)==[]&&segment_context(s)==0
 assert validate_segment(a,h,[],[]) is .Err(.MissingSegment)
 assert validate_segment(a,h,[0],[1]) is .Err(.UnexpectedSegment)
 let .Ok(v)=local_view(a,32,31,0) else{{assert false;return}}
 let .Ok(f)=finality(a,v,[0]) else{{assert false;return}}
 assert f.vf==0&&f.vff==ORIGIN&&!f.violation&&f.archive_only
 let .Ok(r)=review(a,h,s,v) else{{assert false;return}}
 let z=summary(r);assert z.skip_pow&&!z.body_status_authenticated&&!z.live_adoption_allowed
 assert request_network_adoption(r) is .Err(.NetworkProofUnavailable)
}}
test "source pin refuses mutation"{{
 let v=small_source();v[7].preimage[0]^=1
 assert open_original(v) is .Err(.PinMismatch)
 let t=small_source();let b=t[2].clone();t[2]=t[3].clone();t[3]=b
 assert open_original(t) is .Err(.PinMismatch)
 assert open_original([]) is .Err(.Bounds)
}}
'''
    full= 'namespace kaspa.archive_pruning\n'+fixture_body(1200,'full')
    checks=[];scenarios=[]
    for pt in (206,402,602):
        hs,fu=hist(pt,1199);rr,ll,ctx=segment(pt)
        # An earlier real archive known-view slice accepts this history guard,
        # then a later local cutoff with older reported point can detect deep fork.
        cut=pt+2;sink=pt;local_pt=pp(sink);fv=finality(cut,sink,local_pt,hs);assert not fv[-1]
        scenarios.append(dict(point=pt,sink=1199,history=hs,future=fu,segment=rr,links=ll,context=ctx,finality=fv))
        checks.append(f'''let .Ok(h{pt})=validate_history(a,{pt},1199,{vector(hs)}) else{{assert false;return}}
 assert history_points(h{pt})=={vector(hs)}&&future_points(h{pt})=={vector(fu)}
 let .Ok(s{pt})=validate_segment(a,h{pt},[{pt}],{vector(rr[1:])}) else{{assert false;return}}
 assert segment_rows(s{pt})=={vector(rr)}&&segment_links(s{pt})=={vector(ll)}&&segment_context(s{pt})=={ctx}
 let .Ok(v{pt})=local_view(a,{cut},{sink},{local_pt}) else{{assert false;return}}
 let .Ok(f{pt})=finality(a,v{pt},{vector(hs)}) else{{assert false;return}}
 assert [f{pt}.cutoff,f{pt}.sink,f{pt}.point,f{pt}.vf,f{pt}.vff,f{pt}.last_known]=={vector(fv[:-1])}&&!f{pt}.violation
 let .Ok(r{pt})=review(a,h{pt},s{pt},v{pt}) else{{assert false;return}}
 let z{pt}=summary(r{pt});assert z{pt}.point=={pt}&&z{pt}.syncer_sink==1199&&z{pt}.skip_pow&&!z{pt}.live_adoption_allowed
 assert z{pt}.segment_digest==unhex({lit(sha(le(ctx)+vrows(rr)+vrows(ll)))})&&z{pt}.history_digest==unhex({lit(sha(vrows(hs)))})
 assert request_network_adoption(r{pt}) is .Err(.NetworkProofUnavailable)
 assert validate_segment(a,h{pt},[{pt}],{vector(rr[2:])}) is .Err(.MissingSegment)
 assert validate_segment(a,h{pt},[{pt}],{vector(rr[1:]+[1199])}) is .Err(.UnexpectedSegment)
 assert validate_segment(a,h{pt},[{pt},1199],{vector(rr[1:])}) is .Err(.InvalidTrusted)
''')
    late=finality(1200,1199,pp(1199),[0,206]);assert late[-1]
    full+=f'''test "native actual non-genesis pruning history"{{
 let .Ok(a)=open_original(full_source()) else{{assert false;return}}
 assert count(a)==1200&&source(a)==unhex({lit(source_pin(1200))})
 assert rows_digest(a)==unhex({lit(source_digest(1200))})
 let .Ok(n)=next_points(a,1199,0) else{{assert false;return}};assert n==[206,402,602]
 let .Ok(n2)=next_points(a,1199,206) else{{assert false;return}};assert n2==[402,602]
 assert validate_history(a,602,1199,[0,602]) is .Err(.WrongPointed)
 assert validate_history(a,602,1199,[402,602]) is .Err(.Unpointed)
 assert validate_history(a,602,1199,[0,402,206,602]) is .Err(.WrongPointed)
 {''.join(checks)}
 // Later real local view rejects too-old last known point; no consensus flags.
 let .Ok(vlate)=local_view(a,1200,1199,{pp(1199)}) else{{assert false;return}}
 let .Ok(flate)=finality(a,vlate,[0,206]) else{{assert false;return}}
 assert [flate.cutoff,flate.sink,flate.point,flate.vf,flate.vff,flate.last_known]=={vector(late[:-1])}&&flate.violation
 assert review(a,h206,s206,vlate) is .Err(.FinalityViolation)
 assert review(a,h206,s602,v206) is .Err(.WrongScope)
 let .Ok(no)=finality(a,vlate,[]) else{{assert false;return}};assert no.violation&&no.last_known==ORIGIN
}}
'''
    pins='namespace kaspa.archive_pruning\nfn archive_source_pin(n:u64)->Option<Vec<u8>>{\n'+''.join(f' if n=={n}{{return .Some(unhex({lit(source_pin(n))}))}}\n' for n in [32,1200])+' .None\n}\n'
    receipt=dict(source_sha256=ARCHIVE_SHA,rust_pin=PIN,scope='Original Custom450 skip-PoW retained all-blue history only',params=B,count=1200,max_anticone=max_anti,pins={str(n):source_pin(n).hex() for n in (32,1200)},rows_digest={str(n):source_digest(n).hex() for n in (32,1200)},pruning_changes=new,scenarios=scenarios,late_finality=late,skip_pow=True,live_adoption=False)
    return {'source.blood':pins,'oracle_tests.blood':vm,'native_full_tests.blood':full,'source-receipt.json':json.dumps(receipt,indent=2)+'\n'}
for name,contents in expected_tests().items():
    p=HERE/name
    if '--check' in sys.argv:assert p.read_text()==contents,name
    else:p.write_text(contents)
print('verified canonical',len(rows),'rows; all-blue max anticone',max_anti,'pruning changes',new)
