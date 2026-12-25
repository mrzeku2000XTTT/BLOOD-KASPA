"""Independent canonical archive/ancestry/window oracle, no Blood outputs as input."""
from pathlib import Path
import argparse,gzip,hashlib,json,copy
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[1]
PIN="2607c4629fe3eddad4e957247c6955358fc96e04"
def le(x,n=8):return x.to_bytes(n,"little")
def hb(h):
 data=le(h['version'],2)+le(len(h['parentsByLevel']))
 for lev in h['parentsByLevel']:data+=le(len(lev))+b''.join(bytes.fromhex(x) for x in lev)
 data+=b''.join(bytes.fromhex(h[k]) for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'))
 data+=le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])
 work=bytes.fromhex(h['blueWork']).lstrip(b'\0')
 return data+le(len(work))+work+bytes.fromhex(h['pruningPoint'])
def hash_header(h):return hashlib.blake2b(hb(h),key=b'BlockHash',digest_size=32).digest()
def own(bits):
 shift=(bits>>24)-3; m=bits&0xffffff
 target=((m<<(8*shift)) if shift>=0 else (m>>(-8*shift)))&((1<<256)-1)
 assert 0<target<(1<<256)-1
 return (1<<256)//(target+1)
def make_pin(rows,code):
 data=b'KBARCH01'+bytes([code])+le(len(rows))
 for h in rows:
  raw=hb(h);data+=bytes.fromhex(h['hash'])+le(len(raw))+raw
 return hashlib.sha256(data).digest()
def arr(v):return '['+','.join(map(str,v))+']'
def lit(b):return 'b"'+b.hex()+'"'
def profile(code):return '.CustomPruning' if code==1 else '.GoReference'
def vectors(*v):return b''.join(le(len(a))+b''.join(le(x) for x in a) for a in v)
def calculate(rows,code,synthesize=False):
 n=len(rows);k,dcap=(20,32) if code==1 else (124,661);mcap=27
 past=[];blue_sets=[];results=[];ids=[];known={}
 for i,h in enumerate(rows):
  ps=[known[x] for x in h['parentsByLevel'][0]] if i else []
  a={i}.union(*(past[j] for j in ps));past.append(a)
  key=lambda j:(results[j]['work'],ids[j])
  if i:
   assert ps and all(p not in past[q] for p in ps for q in ps if p!=q)
   sp=max(ps,key=key)
   live=set(blue_sets[sp])|{sp};bl=[sp];red=[]
   def anti(x,y):return x not in past[y] and y not in past[x]
   for j in sorted(a-{i}-past[sp],key=key):
    peers=[p for p in live if anti(p,j)]
    # Independent, directly recompute all blue anticone sizes.
    if len(bl)==k+1 or len(peers)>k or any(sum(anti(p,q) for q in live)>=k for p in peers):red.append(j)
    else:bl.append(j);live.add(j)
   score=len(live);work=results[sp]['work']+sum(own(rows[j]['bits']) for j in bl)
   merge=[sp]+sorted(a-{i}-past[sp],key=key,reverse=True)
   thresh=max(0,score-2*dcap);non=merge if sp==0 else [j for j in merge if results[j]['score']<thresh]
   eligible=[j for j in merge if j not in non]
   daa=results[sp]['daa']+len(eligible)
   ds=[j for ix,j in enumerate(eligible,results[sp]['daa']+1) if ix%2==0]
   ms=[j for ix,j in enumerate(eligible,results[sp]['daa']+1) if ix%10==0]
   pd=results[sp]['dw'];pm=results[sp]['mw']
   # No incremental-cache reuse in this oracle: walk selected history and
   # reconstruct sample stream from every ancestor's eligible members.
   stream_d=list(ds);stream_m=list(ms);ptr=sp
   while ptr:
    z=results[ptr]
    stream_d += [j for ix,j in enumerate(z['eligible'],results[z['sp']]['daa']+1) if ix%2==0]
    stream_m += [j for ix,j in enumerate(z['eligible'],results[z['sp']]['daa']+1) if ix%10==0]
    ptr=z['sp']
   assert len(stream_d)==len(set(stream_d)) and len(stream_m)==len(set(stream_m))
   dw=sorted(stream_d,key=key,reverse=True)[:dcap];mw=sorted(stream_m,key=key,reverse=True)[:mcap]
   assert set(dw)<=a-{i} and set(mw)<=a-{i}
   if synthesize:
    h.update(blueScore=score,blueWork=work.to_bytes(24,'big').hex(),daaScore=daa);h['hash']=hash_header(h).hex()
   assert h['blueScore']==score and int(h['blueWork'],16)==work and h['daaScore']==daa,(i,score,work,daa)
   for lv in h['parentsByLevel']:
    prs=[known[x] for x in lv];assert prs and len(prs)==len(set(prs)) and all(p in a-{i} for p in prs)
    assert all(p not in past[q] for p in prs for q in prs if p!=q)
   assert known[h['pruningPoint']] in a-{i}
  else:
   sp=n;live=set();bl=[];red=[];merge=[];non=[];eligible=[];ds=[];ms=[];dw=[];mw=[];pd=[];pm=[];score=work=daa=0
  id=bytes.fromhex(h['hash']);assert hash_header(h)==id and h['hash'] not in known
  ids.append(id);known[h['hash']]=i;blue_sets.append(live)
  results.append(dict(row=i,sp=sp,ps=ps,bl=bl,red=red,merge=merge,non=non,eligible=eligible,ds=ds,ms=ms,dw=dw,mw=mw,pd=pd,pm=pm,score=score,work=work,daa=daa,id=id.hex()))
 out=b''
 for r,h in zip(results,rows):
  out+=hashlib.sha256(le(r['row'])+le(r['sp'])+vectors(*(r[j] for j in ('ps','bl','red','merge','non','eligible','ds','ms','dw','mw','pd','pm')))+bytes.fromhex(r['id'])+r['work'].to_bytes(24,'big')+le(r['score'])+le(r['daa'])+le(h['timestamp'])+le(h['bits'])).digest()
 # Exact pairwise ancestry relation, including self.
 ancestry=hashlib.sha256(b''.join(bytes(a in ps for a in range(n)) for ps in past)).digest()
 return results,hashlib.sha256(out).digest(),ancestry
COMMON='''namespace kaspa.archive_authority
fn unhex(s:[u8])->Vec<u8>{
    let v:Vec<u8>=[]
    for j in 0..s.len()/2{
        let a=s[2*j];let b=s[2*j+1]
        let x=if a<=57{a-48}else{a-87}
        let y=if b<=57{b-48}else{b-87}
        v.push((x<<4)|y)
    }
    v
}
fn input_row(id:[u8],raw:[u8])->HeaderInput{
    HeaderInput{id:unhex(id),preimage:unhex(raw)}
}
fn append_rows(mut b:Vec<u8>,v:[u64]){
    append64(mut b,v.len())
    for j in v{append64(mut b,j)}
}
fn ctx_digest(c:Context)->Vec<u8>{
    let b:Vec<u8>=[]
    append64(mut b,c.row);append64(mut b,c.selected_parent)
    append_rows(mut b,c.direct_parents);append_rows(mut b,c.blues);append_rows(mut b,c.reds)
    append_rows(mut b,c.ordered_mergeset);append_rows(mut b,c.non_daa);append_rows(mut b,c.eligible)
    append_rows(mut b,c.difficulty_samples);append_rows(mut b,c.median_samples)
    append_rows(mut b,c.difficulty_cache);append_rows(mut b,c.median_cache)
    append_rows(mut b,c.parent_difficulty_cache);append_rows(mut b,c.parent_median_cache)
    for x in c.record.id{b.push(x)}
    for x in c.record.work_be{b.push(x)}
    append64(mut b,c.record.blue_score);append64(mut b,c.record.daa_score)
    append64(mut b,c.record.timestamp_ms);append64(mut b,c.record.bits.to_u64())
    bytes(std.crypto.sha256(b))
}
fn all_contexts(a:VerifiedArchive)->Vec<u8>{
    let b:Vec<u8>=[]
    for j in 0..row_count(a){
        let .Some(c)=context_at(a,j) else{return []}
        for x in ctx_digest(c){b.push(x)}
    }
    bytes(std.crypto.sha256(b))
}
fn ancestry_digest(a:VerifiedArchive)->Vec<u8>{
    let b:Vec<u8>=[]
    for j in 0..row_count(a){for i in 0..row_count(a){
        b.push(if ancestor(a.past,a.words,i,j){1u8}else{0u8})
    }}
    bytes(std.crypto.sha256(b))
}
'''
def fixture_fn(name,rows):
 return f'fn {name}()->Vec<HeaderInput>{{\n    let rows:Vec<HeaderInput>=[]\n'+''.join(f'    rows.push(input_row({lit(bytes.fromhex(h["hash"]))},{lit(hb(h))}))\n' for h in rows)+'    rows\n}\n'
def fixture_test(name,fn,rows,code,res,digest,anc):
 return f'''test "{name}" {{
    let f={fn}()
    let expected:Vec<u8>={arr(make_pin(rows,code))}
    assert snapshot_pin({profile(code)},f)==.Some(expected.clone())
    let .Ok(a)=open_archive({profile(code)},f,expected) else{{assert false;return}}
    assert committed_pin(a)==expected && archive_profile(a)=={profile(code)} && row_count(a)=={len(rows)}
    assert all_contexts(a)=={arr(digest)}
    assert ancestry_digest(a)=={arr(anc)}
    let .Ok(c)=context_for(a,f[{len(rows)-1}]) else{{assert false;return}}
    assert c.record.daa_score=={res[-1]['daa']} && c.record.blue_score=={res[-1]['score']}
    assert c.difficulty_cache=={arr(res[-1]['dw'])} && c.median_cache=={arr(res[-1]['mw'])}
    assert context_at(a,{len(rows)}) is .None
}}
'''
paths=[('custom','goref_custom_pruning_depth',221,1,25),('goref1060','goref-1060-tx-265-blocks',266,2,15),('goref5000','goref-notx-5000-blocks',512,2,15)]
vm=[COMMON];native=['namespace kaspa.archive_authority\n'];receipt={}
for name,folder,count,code,small in paths:
 p=ROOT/'testing/integration/testdata/dags_for_json_tests'/folder/'blocks.json.gz'
 with gzip.open(p,'rt') as f:
  config=json.loads(next(f));rows=[json.loads(next(f))['header'] for _ in range(count)]
 assert config['skip_proof_of_work'] and config['crescendo_activation']==0
 for lane,target,num in [(vm,name+'_small',small),(native,name+'_full',count)]:
  subset=rows[:num];res,digest,anc=calculate(subset,code)
  lane.append(fixture_fn(target,subset));lane.append(fixture_test(f'{target}: all actual header-derived contexts and ancestry',target,subset,code,res,digest,anc))
  receipt[target]=dict(source=str(p.relative_to(ROOT)),source_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),profile=code,config=config,
   rows=num,pin=make_pin(subset,code).hex(),contexts_digest=digest.hex(),ancestry_digest=anc.hex(),
   difficulty_evictions=sum(max(0,len(r['pd'])+len(r['ds'])-config['difficulty_window_size']) for r in res),
   median_evictions=sum(max(0,len(r['pm'])+len(r['ms'])-27) for r in res),cache_refs=sum(len(r['dw'])+len(r['mw']) for r in res),results=res)
 z=receipt[name+'_full'];print(name,count,z['pin'],z['difficulty_evictions'],z['median_evictions'])
 # Keep original genesis to build transparent synthetic structural controls.
 if name=='custom':custom_rows=rows[:25]
def synthetic_graph(parents):
 g=copy.deepcopy(custom_rows[0]);rows=[g]
 # Forward synthetic headers constructed from already known parent IDs;
 # recompute independent graph state incrementally. Fixed nonces only.
 for i,ps in enumerate(parents[1:],1):
  h=copy.deepcopy(g)
  h.update(version=1,parentsByLevel=[[rows[p]['hash'] for p in ps]],pruningPoint=g['hash'],
           timestamp=g['timestamp']+1000*i,nonce=i)
  h['hashMerkleRoot']=hashlib.sha256(b'synthetic-archive-row'+le(i)).hexdigest()
  rows.append(h)
  calculate(rows,1,True)
 return rows
for name,parents,lane in [('synthetic_red',[[]]+[[0] for _ in range(23)]+[list(range(1,24))],vm),
 ('synthetic_stale',[[]]+[[i-1] for i in range(1,72)]+[[0],[71,72]],native)]:
 rows=synthetic_graph(parents);res,digest,anc=calculate(rows,1)
 lane.append(fixture_fn(name,rows));lane.append(fixture_test(name+' full contexts',name,rows,1,res,digest,anc))
 print(name,'red',len(res[-1]['red']),'non',res[-1]['non'])
 receipt[name]=dict(profile=1,rows=len(rows),pin=make_pin(rows,1).hex(),contexts_digest=digest.hex(),ancestry_digest=anc.hex(),results=res,synthetic=True)
# Independent reseals and terminal-row mutations isolate semantic validation.
# Retain actual full rows 0..10 where row10 has two parents and old cache.
bad=custom_rows[:11]
vm.append(fixture_fn('negative_base',bad))
for name,field,value,err in [
 ('wrong_blue_score','blueScore',bad[-1]['blueScore']+1,'BlueMismatch'),
 ('wrong_work','blueWork',(int(bad[-1]['blueWork'],16)+1).to_bytes(24,'big').hex(),'BlueMismatch'),
 ('wrong_daa','daaScore',bad[-1]['daaScore']+1,'DaaMismatch'),
 ('wrong_direct_parent','parentsByLevel',[['aa'*32]],'BadTopology'),
 ('future_indirect','parentsByLevel',[bad[-1]['parentsByLevel'][0],['aa'*32]],'InvalidIndirectParent'),
 ('nonancestor_indirect','parentsByLevel',[bad[-1]['parentsByLevel'][0],[bad[8]['hash']]],'InvalidIndirectParent'),
 ('duplicate_direct','parentsByLevel',[[bad[7]['hash'],bad[7]['hash']]],'BadTopology'),
 ('ancestor_pair','parentsByLevel',[[bad[7]['hash'],bad[0]['hash']]],'BadTopology'),
 ('bad_pruning','pruningPoint',bad[8]['hash'],'InvalidPruningReference')]:
 h=copy.deepcopy(bad[-1]);h[field]=value;h['hash']=hash_header(h).hex();rows=bad[:-1]+[h]
 vm.append(f'''test "recommitted canonical {name}" {{
    let f=negative_base()
    f[10]=input_row({lit(bytes.fromhex(h['hash']))},{lit(hb(h))})
    assert open_archive(.CustomPruning,f,{arr(make_pin(rows,1))}) is .Err(.{err})
}}
''')
sources=['consensus/src/processes/ghostdag/protocol.rs','consensus/src/processes/ghostdag/ordering.rs',
         'consensus/src/processes/window.rs','consensus/src/processes/difficulty.rs','consensus/src/model/stores/ghostdag.rs',
         'consensus/core/src/config/genesis.rs','consensus/core/src/config/params.rs']
copied={'coloring.blood':'ghostdag-bounded-archive/coloring.blood',
        'header.blood':'header-parser/header.blood','parse.blood':'header-parser/parse.blood',
        'hash.blood':'header-parser/hash.blood','work.blood':'block-work/work.blood'}
for f,src in copied.items():assert (HERE/f).read_bytes()==(HERE.parent/src).read_bytes()
source_digest={x:hashlib.sha256((ROOT/x).read_bytes()).hexdigest() for x in sources}
reused_digest={x:dict(source='blood-port/'+src,sha256=hashlib.sha256((HERE/x).read_bytes()).hexdigest()) for x,src in copied.items()}
outs={'oracle_tests.blood' :'\n'.join(vm),'native_full_tests.blood':'\n'.join(native),
      'source-receipt.json':json.dumps({'pin':PIN,'upstream_sources':source_digest,'byte_identical_reuse':reused_digest,'fixtures':receipt},sort_keys=True,separators=(',',':'))+'\n'}
pa=argparse.ArgumentParser();pa.add_argument('--check',action='store_true');opt=pa.parse_args()
for f,s in outs.items():
 if opt.check:assert (HERE/f).read_text()==s,f
 else:(HERE/f).write_text(s)
