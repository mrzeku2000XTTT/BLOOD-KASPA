"""Independent request/topological scheduler oracle over real captured headers."""
from pathlib import Path
import argparse,gzip,hashlib,json,heapq,collections
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
P=HERE.parent/'tn10-header-bundle-context/public-header-bundle.json.gz'
PR=HERE.parent/'tn10-header-bundle-context/source-receipt.json'
W=HERE.parent/'tn10-window-history-bootstrap/source-receipt.json'
proof=json.loads(PR.read_text());win=json.loads(W.read_text());capture=json.loads(gzip.decompress(P.read_bytes()))
full=capture['rows']
assert proof['projection_sha256']==hashlib.sha256(P.read_bytes()).hexdigest()==win['source_projection_sha256']
assert win['bundle_pin']==proof['fixtures']['actual_full']['pin']
def le(v,n=8):return int(v).to_bytes(n,'little')
def hb(h):
 b=le(h['version'],2)+le(len(h['parents']))
 for lev in h['parents']:b+=le(len(lev['parentHashes']))+b''.join(bytes.fromhex(x) for x in lev['parentHashes'])
 b+=b''.join(bytes.fromhex(h[k]) for k in ['hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'])
 b+=le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])
 w=int(h['blueWork'],16).to_bytes(24,'big').lstrip(b'\0')
 return b+le(len(w))+w+bytes.fromhex(h['pruningPoint'])
def pin(rows):
 b=b'KBTN1001'+le(len(rows))
 for r in rows:
  raw=hb(r['header']);id=bytes.fromhex(r['id'])
  assert hashlib.blake2b(raw,key=b'BlockHash',digest_size=32).digest()==id
  b+=id+le(len(raw))+raw
 return hashlib.sha256(b).digest()
assert pin(full).hex()==win['bundle_pin']
def arr(v):return '['+','.join(map(str,v))+']'
def lit(b):return 'b"'+b.hex()+'"'
def vi(x):
 out=b''
 while x>=128:out+=bytes([(x&127)|128]);x>>=7
 return out+bytes([x])
def request_payload(hashes):return b''.join(b'\x0a\x22\x0a\x20'+h for h in hashes)
def envelope(payload,route):return vi(10*8+2)+vi(len(payload))+payload+vi(102*8)+vi(route)
def list_hash(v):return le(len(v))+b''.join(v)
def list_num(v):return le(len(v))+b''.join(le(x) for x in v)
def blob(v):return le(len(v))+v
def oracle(rows,visible,batch_size,route,history=None):
 n=len(rows);ids=[bytes.fromhex(r['id']) for r in rows];known={x:i for i,x in enumerate(ids)}
 V=set(visible);vis={ids[i] for i in V}
 direct=[[bytes.fromhex(x) for x in r['header']['parents'][0]['parentHashes']] for r in rows]
 higher=[[bytes.fromhex(x) for l in r['header']['parents'][1:] for x in l['parentHashes']] for r in rows]
 pruning=[bytes.fromhex(r['header']['pruningPoint']) for r in rows]
 req={}
 for i in sorted(V):
  for k,items in enumerate([direct[i],higher[i],[pruning[i]]]):
   for h in items:
    if h in vis:continue
    count,aff=req.setdefault(h,([0,0,0],set()))
    count[k]+=1;aff.add(i)
 records=[]
 for h,(counts,aff) in req.items():
  kind=next(i for i,x in enumerate(counts) if x)
  records.append(dict(id=h,kind=kind,local=h in known,counts=counts,first=min(aff),affected=sorted(aff)))
 records.sort(key=lambda r:(r['kind'],r['first'],r['id']))
 wire=[r['id'] for r in records if r['kind']==0 and not r['local']]
 batches=[]
 for first in range(0,len(wire),batch_size):
  hs=wire[first:first+batch_size];p=request_payload(hs);rid=route+len(batches)
  batches.append(dict(route=rid,ids=hs,payload=p,envelope=envelope(p,rid)))
 children=collections.defaultdict(list);deg={}
 for i in V:
  parents=[known[h] for h in direct[i] if h in vis];deg[i]=len(parents)
  for p in parents:children[p].append(i)
 heap=[(ids[i],i) for i in V if deg[i]==0];heapq.heapify(heap);order=[];waits=[];frontiers={}
 all_visible=len(V)==n
 assert not all_visible or history is not None
 while heap:
  _,i=heapq.heappop(heap);order.append(i)
  md=sorted(set(direct[i])-vis);mh=sorted(set(higher[i])-vis)
  f=set(md)
  for p in direct[i]:
   if p in vis:f|=frontiers[known[p]]
  frontiers[i]=f;f=sorted(f)
  dr=not md;ar=not f;hr=not mh
  wait=0 if not dr else 1 if not ar else 2 if not hr else 3
  if all_visible:
   w=history[i];hints=[w['anchor'],w['links'],w['daa_capacity_deficit'],w['daa_minimum_deficit'],w['median_capacity_deficit']]
  else:hints=[n,0,661,150,27]
  waits.append(dict(row=i,id=ids[i],wait=wait,md=md,mh=mh,front=f,dr=dr,ar=ar,hr=hr,pp=pruning[i] in vis,hint=all_visible,hints=hints))
  for c in children[i]:
   deg[c]-=1
   if deg[c]==0:heapq.heappush(heap,(ids[c],c))
 assert len(order)==len(V)
 summary=[len(V),len(records),len(wire),sum(r['kind']==1 and not r['local'] for r in records),
          sum(r['kind']==2 and not r['local'] for r in records),sum(r['local'] for r in records),
          sum(w['dr'] for w in waits),sum(w['ar'] for w in waits),0,0,0]
 # Canonical output transcript across every request, queued row and wire byte.
 out=b''.join(map(le,summary))+pin(rows)+list_num(order)
 for r in records:
  out+=hashlib.sha256(r['id']+bytes([r['kind'],r['local']])+b''.join(map(le,r['counts']))+le(r['first'])+list_num(r['affected'])).digest()
 for w in waits:
  out+=hashlib.sha256(le(w['row'])+w['id']+bytes([w['wait']])+list_hash(w['md'])+list_hash(w['mh'])+list_hash(w['front'])+
   bytes([w['dr'],w['ar'],w['hr'],w['pp'],1,0,0,0,0,0,w['hint']])+b''.join(map(le,w['hints']))+bytes([0,0])).digest()
 for b in batches:
  out+=hashlib.sha256(le(b['route'])+le(10)+list_hash(b['ids'])+blob(b['payload'])+blob(b['envelope'])+b'\0').digest()
 return dict(digest=hashlib.sha256(out).hexdigest(),summary=summary,order=order,requests=records,waits=waits,batches=batches,
             occurrence_counts=[sum(r['counts'][j] for r in records) for j in range(3)])
COMMON='''namespace kaspa.tn10_frontier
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
fn in_row(id:[u8],raw:[u8])->kaspa.tn10_bundle.Input{kaspa.tn10_bundle.Input{id:unhex(id),preimage:unhex(raw)}}
fn append64(mut b:Vec<u8>,v:u64){for j in 0..8{b.push(((v>>(8*j))&255).to_u8())}}
fn flag(v:bool)->u8{if v{1u8}else{0u8}}
fn nums(mut b:Vec<u8>,v:[u64]){append64(mut b,v.len());for x in v{append64(mut b,x)}}
fn hashes(mut b:Vec<u8>,v:[Vec<u8>]){append64(mut b,v.len());for h in v{for x in h{b.push(x)}}}
fn blob(mut b:Vec<u8>,v:[u8]){append64(mut b,v.len());for x in v{b.push(x)}}
fn kind_code(k:Kind)->u8{if k is .DirectParent{0}else if k is .HigherParent{1}else{2}}
fn wait_code(k:Wait)->u8{
    if k is .DirectReferences{0}else if k is .AncestorFrontier{1}else if k is .HigherReferences{2}else{3}
}
fn summary_vec(s:Summary)->Vec<u64>{
    [s.visible_count,s.request_count,s.external_direct_count,s.external_higher_only_count,
     s.external_declared_pruning_only_count,s.local_reveal_count,s.direct_ready_count,s.ancestry_ready_count,
     s.full_context_ready_count,s.ibd_body_ready_count,s.live_admission_count]
}
fn digest(p:Plan)->Vec<u8>{
    let out:Vec<u8>=[]
    let s=summary(p);for x in summary_vec(s){append64(mut out,x)}
    for x in s.bundle_pin{out.push(x)}
    nums(mut out,relative_order(p))
    for r in requests(p){
        let v:Vec<u8>=[]
        for x in r.id{v.push(x)}
        v.push(kind_code(r.kind));v.push(flag(r.known_verified_not_visible))
        append64(mut v,r.direct_occurrences);append64(mut v,r.higher_occurrences);append64(mut v,r.declared_pruning_occurrences)
        append64(mut v,r.earliest_row);nums(mut v,r.affected_rows)
        for x in std.crypto.sha256(v){out.push(x)}
    }
    for w in row_waits(p){
        let v:Vec<u8>=[]
        append64(mut v,w.row);for x in w.id{v.push(x)}
        v.push(wait_code(w.wait));hashes(mut v,w.missing_direct);hashes(mut v,w.missing_higher);hashes(mut v,w.unresolved_direct_frontier)
        for x in [w.direct_parents_visible,w.observed_ancestry_complete,w.explicit_higher_visible,w.declared_pruning_reference_visible,
            w.proof_verified_in_bundle,w.predecessor_status_authenticated,w.processing_pruning_authenticated,w.historical_clock_verified,
            w.daa_window_authenticated,w.pmt_window_authenticated,w.full_pool_window_hint_available]{v.push(flag(x))}
        append64(mut v,w.conditional_window_anchor);append64(mut v,w.conditional_window_links)
        append64(mut v,w.conditional_daa_capacity_deficit);append64(mut v,w.conditional_daa_minimum_deficit);append64(mut v,w.conditional_median_capacity_deficit)
        v.push(flag(w.ibd_body_fetch_allowed));v.push(flag(w.live_admission_allowed))
        for x in std.crypto.sha256(v){out.push(x)}
    }
    for b in dry_run_batches(p){
        let v:Vec<u8>=[]
        append64(mut v,b.request_id.to_u64());append64(mut v,b.payload_field.to_u64());hashes(mut v,b.ids)
        blob(mut v,b.nested_payload);blob(mut v,b.envelope);v.push(flag(b.transmission_allowed))
        for x in std.crypto.sha256(v){out.push(x)}
    }
    let h:Vec<u8>=[];for x in std.crypto.sha256(out){h.push(x)};h
}
'''
def fixture_fn(name,rows):
 return f'fn {name}()->Vec<kaspa.tn10_bundle.Input>{{\n    let f:Vec<kaspa.tn10_bundle.Input>=[]\n'+''.join(f'    f.push(in_row({lit(bytes.fromhex(r["id"]))},{lit(hb(r["header"]))}))\n' for r in rows)+'    f\n}\n'
def check_plan(var,r):
 return f'    assert summary_vec(summary({var}))=={arr(r["summary"])} && digest({var})=={arr(bytes.fromhex(r["digest"]))}\n'
def serialize(v):
 if isinstance(v,bytes):return v.hex()
 if isinstance(v,list):return [serialize(x) for x in v]
 if isinstance(v,dict):return {k:serialize(x) for k,x in v.items()}
 return v
pair=[full[1],full[5]]
assert pin(pair).hex()==proof['fixtures']['actual_pair']['pin']
pair_history=[dict(anchor=0,links=0,daa_capacity_deficit=661,daa_minimum_deficit=150,median_capacity_deficit=27),
              dict(anchor=0,links=1,daa_capacity_deficit=661,daa_minimum_deficit=150,median_capacity_deficit=27)]
allhist=win['full_rows'];route=305419896
pair_empty=oracle(pair,[],2,route)
pair_child=oracle(pair,[1],2,route)
pair_full=oracle(pair,[1,0],2,route,pair_history)
full_plan=oracle(full,list(range(len(full))),2,route,allhist)
full_sparse=oracle(full,[250],2,route)
full_after=oracle(full,[250,249],2,route)
full_noncontiguous=oracle(full,[0,3,5,38,98,198,250],2,route)
print('full',full_plan['summary'],'occurrences',full_plan['occurrence_counts'],'digest',full_plan['digest'],flush=True)
print('pair full',pair_full['summary'],'child',pair_child['summary'],flush=True)
print('sparse',full_sparse['summary'],'after',full_after['summary'],'noncontiguous',full_noncontiguous['summary'],flush=True)
vm=COMMON+fixture_fn('actual_pair',pair)+f'''test "real two-header proof pool offline reveal and canonical frontier" {{
    let f=actual_pair();let pin:Vec<u8>={arr(pin(pair))}
    let .Ok(b)=kaspa.tn10_bundle.open_bundle(f,pin,{max(int(r['header']['timestamp']) for r in pair)}) else{{assert false;return}}
    let bad=f.clone();bad[0].preimage[0]=255
    assert prepare(b,bad) is .Err(.Binding)
    let .Ok(s)=prepare(b,f) else{{assert false;return}}
    assert committed_pin(s)==pin && verified_pool_count(s)==2
    assert reveal_rows(mut s,[1,99]) is .Err(.UnknownVerifiedHeader)
    let .Ok(empty)=make_plan(s,2,{route}) else{{assert false;return}}
{check_plan('empty',pair_empty)}    assert reveal(mut s,f[1].id)==.Ok(true)
    assert reveal(mut s,f[1].id)==.Ok(false)
    let .Ok(child)=make_plan(s,2,{route}) else{{assert false;return}}
{check_plan('child',pair_child)}    assert summary(child).local_reveal_count>=1 && dry_run_batches(child).len()==0
    assert reveal(mut s,f[0].id)==.Ok(true)
    let .Ok(all)=make_plan(s,2,{route}) else{{assert false;return}}
{check_plan('all',pair_full)}    let ws=row_waits(all)
    assert ws[0].row==0 && ws[1].row==1 && ws[1].direct_parents_visible
    assert ws[1].unresolved_direct_frontier.len()==3 && !ws[1].live_admission_allowed
    assert reveal(mut s,requests(all)[0].id) is .Err(.UnknownVerifiedHeader)
    assert make_plan(s,0,{route}) is .Err(.Bounds)
    assert make_plan(s,65,{route}) is .Err(.Bounds)
    assert make_plan(s,1,0) is .Err(.Route)
    assert make_plan(s,1,4294967295u32) is .Err(.Route)
}}
'''
native='namespace kaspa.tn10_frontier\n'+fixture_fn('actual_full',full)+f'''test "actual full 251 proof bundle deduplicated external requests and gated topo queue" {{
    let f=actual_full();let pin:Vec<u8>={arr(pin(full))}
    let .Ok(b)=kaspa.tn10_bundle.open_bundle(f,pin,{max(int(r['header']['timestamp']) for r in full)}) else{{assert false;return}}
    let .Ok(s)=prepare(b,f) else{{assert false;return}}
    let alternate=s.clone()
    // Deliberately out of order, real source rows already externally pinned
    // and actually proof-checked, not fabricated received network headers.
    assert reveal_rows(mut s,[250])==.Ok(1)
    let .Ok(sparse)=make_plan(s,2,{route}) else{{assert false;return}}
{check_plan('sparse',full_sparse)}    assert reveal_rows(mut s,[249])==.Ok(1)
    let .Ok(next)=make_plan(s,2,{route}) else{{assert false;return}}
{check_plan('next',full_after)}    assert reveal_rows(mut alternate,[198,0,250,38,98,3,5])==.Ok(7)
    let .Ok(noncontiguous)=make_plan(alternate,2,{route}) else{{assert false;return}}
{check_plan('noncontiguous',full_noncontiguous)}    let rev:Vec<u64>=[]
    for i in 0..251{{rev.push(250-i)}}
    assert reveal_rows(mut s,rev)==.Ok(249)
    let .Ok(all)=make_plan(s,2,{route}) else{{assert false;return}}
{check_plan('all',full_plan)}    assert summary(all).external_direct_count==5 && summary(all).direct_ready_count==247
    assert summary(all).ancestry_ready_count==0 && summary(all).live_admission_count==0
    assert dry_run_batches(all).len()==3
    // An independent visibility order on same verified pool must yield
    // byte-identical canonical requests/topological queue and wire plan.
    let asc:Vec<u64>=[];for i in 0..251{{asc.push(i)}}
    assert reveal_rows(mut alternate,asc)==.Ok(244)
    let .Ok(other)=make_plan(alternate,2,{route}) else{{assert false;return}}
    assert digest(other)==digest(all)
}}
'''
# Scope and every source hash; no proof oracle re-run. Previous proof and
# window expected receipts independently checked by their own generators.
sources=['tn10-header-bundle-context/bundle.blood','tn10-window-history-bootstrap/history.blood','peer-sync-messages/payload.blood',
         'peer-message-stream/stream/envelope.blood','peer-message-stream/deps/grpc-record/record.blood']
receipt=dict(pin=proof['pin'],projection_sha256=hashlib.sha256(P.read_bytes()).hexdigest(),proof_receipt_sha256=hashlib.sha256(PR.read_bytes()).hexdigest(),
 window_receipt_sha256=hashlib.sha256(W.read_bytes()).hexdigest(),original_batch_sha256=capture['original_batch_sha256'],
 sources={s:hashlib.sha256((HERE.parent/s).read_bytes()).hexdigest() for s in sources},
 pair_pin=pin(pair).hex(),full_pin=pin(full).hex(),route_start=route,batch_size=2,
 scenarios=serialize(dict(pair_empty=pair_empty,pair_child=pair_child,pair_full=pair_full,
 full_sparse=full_sparse,full_after=full_after,full_noncontiguous=full_noncontiguous,full_plan=full_plan)))
outs={'oracle_tests.blood':vm,'native_full_tests.blood':native,'source-receipt.json':json.dumps(receipt,separators=(',',':'),sort_keys=True)+'\n'}
pa=argparse.ArgumentParser();pa.add_argument('--check',action='store_true');opt=pa.parse_args()
for f,s in outs.items():
 if opt.check:assert (HERE/f).read_text()==s,f
 else:(HERE/f).write_text(s)
