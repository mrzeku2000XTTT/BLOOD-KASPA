"""Independent real canonical header, fixed PoW, set ancestry, higher-level context oracle."""
from pathlib import Path
import argparse,gzip,hashlib,json,copy
import pow_oracle
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
PIN='2607c4629fe3eddad4e957247c6955358fc96e04'
src=HERE/'public-header-bundle.json.gz';projection=json.loads(gzip.decompress(src.read_bytes()))
pinned=ROOT/'blood-port/live-header-fixtures/fixtures/tn10-getblocks.json'
assert hashlib.sha256(pinned.read_bytes()).hexdigest()==projection['pinned_first_five_sha256']
for i,b in enumerate(json.loads(pinned.read_bytes())['capture']['response']['blocks']):
 assert projection['rows'][i]=={'id':b['verboseData']['hash'],'header':b['header']}
GEN=bytes.fromhex('f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370')
def le(v,n=8):return int(v).to_bytes(n,'little')
def hb(h,override=False):
 data=le(h['version'],2)+le(len(h['parents']))
 for lev in h['parents']:data+=le(len(lev['parentHashes']))+b''.join(bytes.fromhex(x) for x in lev['parentHashes'])
 data+=b''.join(bytes.fromhex(h[k]) for k in ['hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'])
 data+=le(0 if override else h['timestamp'])+le(h['bits'],4)+le(0 if override else h['nonce'])+le(h['daaScore'])+le(h['blueScore'])
 work=int(h['blueWork'],16).to_bytes(24,'big').lstrip(b'\0')
 return data+le(len(work))+work+bytes.fromhex(h['pruningPoint'])
def addr(h):return hashlib.blake2b(hb(h),key=b'BlockHash',digest_size=32).digest()
def target(bits):
 e,m=bits>>24,bits&0xffffff;out=m>>(8*(3-e)) if e<=3 else (m<<(8*(e-3)))%(1<<256)
 assert 0<out<1<<255 and m<=0x7fffff
 return out
def own(bits):return (1<<256)//(target(bits)+1)
def make_pin(rows):
 b=b'KBTN1001'+le(len(rows))
 for r in rows:
  raw=hb(r['header']);b+=bytes.fromhex(r['id'])+le(len(raw))+raw
 return hashlib.sha256(b).digest()
def arr(v):return '['+','.join(map(str,v))+']'
def lit(b):return 'b"'+b.hex()+'"'
raw=projection['rows']
proofs=[]
for i,r in enumerate(raw):
 h=r['header'];assert addr(h).hex()==r['id'],i
 pre=hashlib.blake2b(hb(h,True),key=b'BlockHash',digest_size=32).digest()
 v,attempt=pow_oracle.pow_value(pre,int(h['timestamp']),int(h['nonce']))
 val=int.from_bytes(v,'little');assert val<=target(h['bits']),(i,r['id'])
 proofs.append(dict(hash=r['id'],pre=pre.hex(),pow=v.hex(),level=max(0,250-val.bit_length()),attempt=attempt))
print('actual PoW pass',len(proofs),'levels',min(p['level'] for p in proofs),max(p['level'] for p in proofs),flush=True)
# No candidate PoW search: the only negative is fixed timestamp+1, checked
# through independent oracle at original nonce (single predetermined mutation).
def calculate(rows,ps):
 ids=[bytes.fromhex(r['id']) for r in rows]; n=len(ids);known=set(ids);hs=[r['header'] for r in rows]
 levs=[[tuple(bytes.fromhex(k) for k in v['parentHashes']) for v in h['parents']] for h in hs]
 ext={x for l in levs for p in l for x in p if x not in known}|{GEN}
 frontier=list(dict.fromkeys(x for l in levs for x in l[0] if x not in known))
 past={x:{x} for x in ext}
 for id,l in zip(ids,levs):
  assert all(x in past for x in l[0])
  past[id]={id}.union(*(past[p] for p in l[0]))
  assert all(x not in past[y] for x in l[0] for y in l[0] if x!=y)
 def rel(x,y):
  if x in past[y]:return 0
  if y in past[x]:return 1
  if y not in known:return 2
  # Proof by contradiction: any obscured path through y's frontier must
  # pass through a stub already in x's past (would cause a cycle).
  return 1 if (set(frontier)&past[y]) <= past[x] else 2
 def at(id,level):
  if id not in known:return None
  l=levs[ids.index(id)]
  return l[level] if level<len(l) else (GEN,)
 def level(row,l):
  d=at(ids[row],l);parents=levs[row][0]
  if any(p not in known for p in parents):return (2,[],list(d),[])
  inherited=[l>ps[ids.index(p)]['level'] for p in parents]
  lists=[at(p,l) if inherit else (p,) for p,inherit in zip(parents,inherited)]
  u=list(dict.fromkeys(x for s in lists for x in s))
  if not set(d)<=set(u):return (4,u,list(d),[])
  if all(inherited) and len({frozenset(v) for v in lists})==1:
   return (1 if set(d)==set(lists[0]) and not(l<len(levs[row]) and list(lists[0])==[GEN]) else 4,u,list(d),list(lists[0]))
  if not set(u)<=known:return (3,u,list(d),[])
  maxs=[x for x in u if not any(x!=y and rel(x,y)==0 for y in u)]
  if any(x!=y and rel(x,y)!=1 for x in maxs for y in maxs):return (3,u,list(d),[])
  return (0 if set(maxs)==set(d) and not(l<len(levs[row]) and maxs==[GEN]) else 4,u,list(d),maxs)
 def key(id):
  h=hs[ids.index(id)];return (int(h['blueWork'],16),id)
 def nums(i):
  x=ids[i];p=levs[i][0]
  if not set(p)<=known:return None
  sp=max(p,key=key)
  if not (set(frontier)&past[x])<=past[sp]:return None
  candidates=(past[x]-past[sp]-{x})&known
  if any(rel(t,sp)!=1 for t in candidates):return None
  m=[sp]+sorted(candidates,key=key,reverse=True)
  if len(m)>248:return None
  header=hs[i];parent=hs[ids.index(sp)]
  ms=int(parent['blueScore'])+1;mx=int(parent['blueScore'])+len(m)
  work0=key(sp)[0]+own(parent['bits']);work1=key(sp)[0]+sum(own(hs[ids.index(t)]['bits']) for t in m)
  threshold=max(0,int(header['blueScore'])-26440)
  eligible=[t for t in m if int(hs[ids.index(t)]['blueScore'])>=threshold]
  d=int(parent['daaScore'])+len(eligible)
  ds=[t for k,t in enumerate(eligible,int(parent['daaScore'])+1) if k%40==0]
  med=[t for k,t in enumerate(eligible,int(parent['daaScore'])+1) if k%100==0]
  return dict(sp=sp,merge=m,expected_daa=d,daa_match=d==int(header['daaScore']),score_min=ms,score_max=mx,
    work_min=work0.to_bytes(24,'big'),work_max=work1.to_bytes(24,'big'),
    blue_match=ms<=int(header['blueScore'])<=mx and work0<=int(header['blueWork'],16)<=work1,
    blue_exact=len(m)==1,ds=ds,med=med)
 def hash_rows(v):return le(len(v))+b''.join(v)
 transcript=b'';lds=b'';reports=[]
 for i,id in enumerate(ids):
  h=hs[i];missing=[x for x in levs[i][0] if x not in known];f=[x for x in frontier if x in past[id]]
  levels=[level(i,l) for l in range(1,min(251,len(levs[i])+1))]
  counts=[sum(z[0]==state for z in levels) for state in range(5)]
  for j,(state,c,d,v) in enumerate(levels,1):
   lds+=hashlib.sha256(le(i)+le(j)+bytes([state])+hash_rows(c)+hash_rows(d)+hash_rows(v)).digest()
  num=nums(i);p=ps[i]
  v=le(i)+id+bytes.fromhex(p['pre'])+bytes.fromhex(p['pow'])+bytes([p['level']])+hash_rows(missing)+hash_rows(f)+bytes.fromhex(h['pruningPoint'])+le(counts[0])+le(counts[1])+le(counts[2]+counts[3])+le(counts[4])
  if num:
   v+=b'\x01'+num['sp']+hash_rows(num['merge'])+le(num['expected_daa'])+bytes([num['daa_match']])+le(num['score_min'])+le(num['score_max'])+num['work_min']+num['work_max']+bytes([num['blue_match'],num['blue_exact']])+hash_rows(num['ds'])+hash_rows(num['med'])+b'\x01'
  else:v+=b'\x00'
  transcript+=hashlib.sha256(v).digest()
  reports.append(dict(row=i,id=id.hex(),level_counts=counts,missing_direct=[x.hex() for x in missing],frontier=[x.hex() for x in f],
   nums=None if num is None else {k:([x.hex() for x in v] if isinstance(v,list) else v.hex() if isinstance(v,bytes) else v) for k,v in num.items()}))
 return dict(rows=n,external=len(ext),context_digest=hashlib.sha256(transcript).hexdigest(),level_digest=hashlib.sha256(lds).hexdigest(),reports=reports)
COMMON='''namespace kaspa.tn10_bundle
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
fn in_row(id:[u8],raw:[u8])->Input{Input{id:unhex(id),preimage:unhex(raw)}}
fn hashes(mut b:Vec<u8>,v:[Vec<u8>]){
    append64(mut b,v.len());for h in v{for x in h{b.push(x)}}
}
fn encode_level(s:LevelState)->u8{
    if s is .LocalReductionMatch{return 0}
    if s is .InheritedSetMatch{return 1}
    if s is .MissingDirectParent{return 2}
    if s is .MissingRelations{return 3}
    4
}
fn all_contexts(b:VerifiedBundle)->Vec<u8>{
    let transcript:Vec<u8>=[]
    for i in 0..count(b){
        let .Some(r)=context_at(b,i) else{return []}
        if !r.proof.passed_declared_target||r.live_admission_allowed||!r.history_wait_required||
            r.historical_wallclock_verified||r.current_processing_pruning_known||r.predecessor_status_authenticated{return []}
        let v:Vec<u8>=[]
        append64(mut v,r.row)
        for x in r.proof.hash{v.push(x)};for x in r.proof.pre_pow{v.push(x)};for x in r.proof.pow_le{v.push(x)}
        v.push(r.proof.block_level)
        hashes(mut v,r.missing_direct);hashes(mut v,r.unresolved_frontier)
        for x in r.declared_pruning_point{v.push(x)}
        append64(mut v,r.known_level_matches);append64(mut v,r.inherited_level_matches)
        append64(mut v,r.unresolved_levels);append64(mut v,r.structural_mismatches)
        if r.numbers is .Some(n){
            if n.complete_daa_window_available||n.complete_median_window_available||!n.prior_numeric_backend_refused_incomplete{return []}
            v.push(1);for x in n.selected_parent{v.push(x)};hashes(mut v,n.exact_members)
            append64(mut v,n.expected_daa_if_parent_and_blue_valid);v.push(if n.daa_matches{1u8}else{0u8})
            append64(mut v,n.blue_score_min);append64(mut v,n.blue_score_max)
            for x in n.blue_work_min{v.push(x)};for x in n.blue_work_max{v.push(x)}
            v.push(if n.blue_bounds_match{1u8}else{0u8});v.push(if n.single_parent_blue_exact{1u8}else{0u8})
            hashes(mut v,n.local_daa_samples);hashes(mut v,n.local_median_samples);v.push(1)
        }else{v.push(0)}
        for x in std.crypto.sha256(v){transcript.push(x)}
    }
    bytes(std.crypto.sha256(transcript))
}
fn level_digest(b:VerifiedBundle)->Vec<u8>{
    let out:Vec<u8>=[]
    for i in 0..count(b){
        let width=b.rows[i].levels.len();let end=if width>250{251}else{width+1}
        for j in 1..end{
            let .Some(l)=level_at(b,i,j) else{return []}
            let v:Vec<u8>=[]
            append64(mut v,i);append64(mut v,j);v.push(encode_level(l.state))
            hashes(mut v,l.candidates);hashes(mut v,l.declared);hashes(mut v,l.derived_if_known)
            for x in std.crypto.sha256(v){out.push(x)}
        }
    }
    bytes(std.crypto.sha256(out))
}
'''
def fixture_fn(name,rows):
 return f'fn {name}()->Vec<Input>{{\n    let f:Vec<Input>=[]\n'+''.join(f'    f.push(in_row({lit(bytes.fromhex(r["id"]))},{lit(hb(r["header"]))}))\n' for r in rows)+'    f\n}\n'
def fixture_test(name,rows,rec):
 clock=max(int(r['header']['timestamp']) for r in rows)
 return f'''test "{name} actual non-skip proof and partial ancestry context transcript" {{
    let f={name}();let expected:Vec<u8>={arr(make_pin(rows))}
    assert bundle_pin(f)==.Some(expected.clone())
    let .Ok(b)=open_bundle(f,expected,{clock}) else{{assert false;return}}
    assert count(b)=={len(rows)} && committed_pin(b)==expected && external_id_count(b)=={rec['external']}
    assert all_contexts(b)=={arr(bytes.fromhex(rec['context_digest']))}
    assert level_digest(b)=={arr(bytes.fromhex(rec['level_digest']))}
    let .Ok(r)=context_for(b,f[{len(rows)-1}]) else{{assert false;return}}
    assert r.replay_clock_ms=={clock} && r.history_wait_required && !r.live_admission_allowed
}}
'''
vm=[COMMON];native=['namespace kaspa.tn10_bundle\n'];receipt={}
for name,n,lane in [('actual_one',1,vm),('actual_small',6,native),('actual_full',251,native)]:
 rows=raw[:n];rec=calculate(rows,proofs[:n]);receipt[name]=rec|{'pin':make_pin(rows).hex(),'proofs':proofs[:n]}
 sums=[sum(r['level_counts'][j] for r in rec['reports']) for j in range(5)]
 print(name,n,'levels',sums,'numeric',sum(r['nums'] is not None for r in rec['reports']),
       'exact single',sum(bool(r['nums'] and r['nums']['blue_exact']) for r in rec['reports']),
       'DAA mismatch',sum(bool(r['nums'] and not r['nums']['daa_match']) for r in rec['reports']),
       'blue mismatch',sum(bool(r['nums'] and not r['nums']['blue_match']) for r in rec['reports']),flush=True)
 lane.append(fixture_fn(name,rows));lane.append(fixture_test(name,rows,rec))
# Two actual public headers from the expanded capture with a complete direct
# edge (original row1 -> row5). Test a selected-parent relative context in VM;
# full six-row and full capture transcripts remain explicit native tests.
pair=[raw[1],raw[5]];pp=[proofs[1],proofs[5]]
pr=calculate(pair,pp)
receipt['actual_pair']=pr|{'pin':make_pin(pair).hex(),'proofs':pp}
vm.append(fixture_fn('actual_pair',pair))
vm.append(f'''test "actual two header edge yields local conditions not historic admission" {{
    let f=actual_pair();let pin:Vec<u8>={arr(make_pin(pair))}
    let .Ok(b)=open_bundle(f,pin,{max(int(r['header']['timestamp']) for r in pair)}) else{{assert false;return}}
    let .Some(n)=local_numbers(b,1) else{{assert false;return}}
    assert n.exact_members==[f[0].id.clone()] && n.selected_parent==f[0].id
    assert n.expected_daa_if_parent_and_blue_valid==658139602 && n.daa_matches && n.blue_bounds_match && n.single_parent_blue_exact
    assert !n.complete_daa_window_available && !n.complete_median_window_available && n.prior_numeric_backend_refused_incomplete
    let .Some(l)=level_at(b,1,1) else{{assert false;return}}
    assert l.state is .LocalReductionMatch && l.derived_if_known==[f[0].id.clone()]
    let .Some(l)=level_at(b,1,50) else{{assert false;return}}
    assert l.state is .InheritedSetMatch
    assert relation_ids(b,f[0].id,f[1].id)==.Some(.KnownAncestor)
    assert relation_ids(b,f[1].id,f[0].id)==.Some(.KnownNotAncestor)
}}
''')
# Deterministic malformed timestamp+1 at unchanged nonce. The prior source
# oracle checks a fixed mutation, never search for a target match.
r=copy.deepcopy(raw[0]);h=r['header'];h['timestamp']=str(int(h['timestamp'])+1);r['id']=addr(h).hex()
pre=hashlib.blake2b(hb(h,True),digest_size=32,key=b'BlockHash').digest()
pv,_=pow_oracle.pow_value(pre,int(h['timestamp']),int(h['nonce']))
assert int.from_bytes(pv,'little')>target(h['bits'])
vm.append(f'''test "recommitted actual header fixed nonce wrong timestamp fails real proof" {{
    let f:Vec<Input>=[in_row({lit(bytes.fromhex(r['id']))},{lit(hb(h))})]
    let expected:Vec<u8>={arr(make_pin([r]))}
    assert open_bundle(f,expected,{int(h['timestamp'])}) is .Err(.InvalidProof(0))
}}
''')
copies={f+'.blood':'header-parser/'+f+'.blood' for f in ['header','hash','parse']}
copies.update({f+'.blood':'pow-validation/'+f+'.blood' for f in ['pow','target']})
copies['isolation.blood']='block-validation/isolation.blood';copies['work.blood']='block-work/work.blood'
copies.update({f+'.blood':'daa-consensus-check/'+f+'.blood' for f in ['candidate','daa','check']})
for f,s in copies.items():assert (HERE/f).read_bytes()==(HERE.parent/s).read_bytes()
sources=['consensus/src/processes/parents_builder.rs','consensus/src/pipeline/header_processor/pre_ghostdag_validation.rs','consensus/src/pipeline/header_processor/pre_pow_validation.rs','consensus/src/pipeline/header_processor/post_pow_validation.rs','consensus/src/processes/window.rs']
prior_pow_source=HERE.parent/'pow-validation/generate.py'
prior_text=prior_pow_source.read_text();snippet=prior_text[prior_text.index('lib=ctypes.CDLL'):prior_text.index('def decode(b):')]
assert (HERE/'pow_oracle.py').read_text()=='"""Fixed-nonce public proof oracle reused from pow-validation/generate.py. No search."""\nimport ctypes,ctypes.util,struct\n'+snippet
r=dict(pin=PIN,prior_proof_oracle_source_sha256=hashlib.sha256(prior_pow_source.read_bytes()).hexdigest(),
 proof_helper_sha256=hashlib.sha256((HERE/'pow_oracle.py').read_bytes()).hexdigest(),projection_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),original_batch_sha256=projection['original_batch_sha256'],
 pinned_first_five_sha256=projection['pinned_first_five_sha256'],scope=projection['source_scope'],
 sources={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in sources},
 copies={f:dict(source='blood-port/'+s,sha256=hashlib.sha256((HERE/f).read_bytes()).hexdigest()) for f,s in copies.items()},fixtures=receipt)
outs={'oracle_tests.blood':'\n'.join(vm),'native_full_tests.blood':'\n'.join(native),
 'source-receipt.json':json.dumps(r,separators=(',',':'),sort_keys=True)+'\n'}
pa=argparse.ArgumentParser();pa.add_argument('--check',action='store_true');opt=pa.parse_args()
for f,s in outs.items():
 if opt.check:assert (HERE/f).read_text()==s,f
 else:(HERE/f).write_text(s)
