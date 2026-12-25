"""Independent Python cached-window oracle; only synthetic public summaries."""
import argparse
import heapq
import random
from pathlib import Path

def row_key(row):
 i,work,hi,score=row
 return ((hi<<184)+work,i.to_bytes(8,"little")+bytes(24))

def oracle(gs,ps,parent,others,cache):
 threshold=max(0,gs-26440)
 # Rust selected parent first, other mergeset combined descending by Work/Hash.
 ordered=[parent]+heapq.nlargest(len(others),others,key=row_key)
 eligible=[]
 excluded=[]
 sampled=[]
 for r in ordered:
  if r[3]<threshold: excluded.append(r[0])
  else:
   eligible.append(r)
   if (ps+len(eligible))%40==0: sampled.append(r)
 return (ps+len(eligible),threshold,len(eligible),[r[0] for r in sampled],
         excluded, heapq.nlargest(661,cache+sampled,key=row_key))

def decl(name,row):
 return f"let {name} = candidate("+",".join(map(str,row))+")"
def arr(rows): return "["+",".join("candidate("+",".join(map(str,r))+")" for r in rows)+"]"
def assertion(gs,ps,parent,others,cache,call):
 score,th,eligible,samples,excluded,window=oracle(gs,ps,parent,others,cache)
 return f'''    let .Some(r) = {call} else {{ assert false; return }}
    assert r.daa_score=={score}
    assert r.blue_score_threshold=={th}
    assert r.eligible_count=={eligible}
    assert ids(r.sampled_ids)=={samples}
    assert ids(r.non_daa_ids)=={excluded}
    assert same_window(r.window,{arr(window)})
'''

chunks=['''// Generated from independent Python oracle; synthetic public data.
namespace kaspa.daa_candidates

fn candidate(id: u64,work: u64,hi: u8,score: u64) -> Candidate {
    let d: Vec<u8>=Vec.filled(32,0u8)
    let w: Vec<u8>=Vec.filled(24,0u8)
    w[0]=hi
    for i in 0..8 {
        d[i]=((id>>(8*i)) & 255).to_u8()
        w[23-i]=((work>>(8*i)) & 255).to_u8()
    }
    Candidate {block_id:move d,blue_work_be:move w,blue_score:score}
}
fn id(d: Vec<u8>) -> u64 {
    let n: u64=0
    for i in 0..8 { n=n|(d[i].to_u64()<<(8*i)) }
    n
}
fn ids(hashes: Vec<Vec<u8>>) -> Vec<u64> {
    let a: Vec<u64>=[]
    for h in hashes { a.push(id(h)) }
    a
}
fn same_window(a: Vec<Candidate>,b: Vec<Candidate>) -> bool {
    if a.len()!=b.len() { return false }
    for i in 0..a.len() {
        if a[i].block_id!=b[i].block_id || a[i].blue_work_be!=b[i].blue_work_be || a[i].blue_score!=b[i].blue_score { return false }
    }
    true
}
fn full_cache(n: u64) -> Vec<Candidate> {
    let out: Vec<Candidate>=[]
    for i in 0..n { out.push(candidate(i+1,i+1,0,7000+i)) }
    out
}
fn genesis_block(is_main: bool) -> Candidate {
    let d=if is_main {main_genesis()} else {tn_genesis()}
    Candidate {block_id:move d,blue_work_be:Vec.filled(24,0u8),blue_score:0}
}
''']
cases=[
 ("sample selected parent boundary",0,39,(99,999,0,1),[],[]),
 ("no sample but eligible count",100,40,(99,1000,0,99),[],[(1,5,0,5)]),
 ("eligibility threshold and index does not count non daa",26540,38,(99,999,0,99),
  [(2,900,0,100),(3,850,0,99),(4,840,0,101),(5,830,0,200)],[(1,100,0,50)]),
 ("unsigned high work byte and raw hash tie",9000,38,(7,900,255,8000),
  [(1,99,0,7000),(256,99,0,7001),(2,1,1,7002)],[]),
 ("threshold saturation",26440,38,(99,900,0,0),[(3,200,0,0),(4,100,0,1)],[]),
 ("max blue score threshold",2**64-1,2**64-1,(99,999,0,0),[],[(1,5,0,0)]),
 ("max parent score no overflow at zero additional",999999,2**64-1,(9,1,0,0),[],[]),
 ("score edge max exact",0,2**64-2,(8,1,0,0),[],[]),
]
# Parent is special first, not normal merge ordering. A deliberately
# synthetic ordering edge covers that behavior separately.
cases.append(("selected parent always first",26500,39,(99,10,0,100),
              [(1,1000,0,100)],[]))
rng=random.Random(17438)
for i in range(24):
 gs=rng.randrange(40000)
 ps=rng.randrange(100000)
 p=(1000,100000,255,rng.randrange(50001))
 others=[(j+2000,rng.randrange(1<<63),rng.randrange(255),rng.randrange(50001)) for j in range(20)]
 cache=[(j+1,rng.randrange(1<<63),rng.randrange(255),rng.randrange(50001)) for j in range(8)]
 cases.append((f"synthetic score-window {i}",gs,ps,p,others,cache))
# Reversal must leave exact results under ordered key.
c=cases[2]
cases.append(("reversed merge and cache input",c[1],c[2],c[3],c[4][::-1],c[5][::-1]))
for name,gs,ps,parent,others,cache in cases:
 chunks.append(f'''test "{name}" {{
    {decl("p",parent)}
    let others: Vec<Candidate>={arr(others)}
    let cache: Vec<Candidate>={arr(cache)}
'''+assertion(gs,ps,parent,others,cache,f"mainnet_from_cache({gs},{ps},p,others,cache)")+"}")
# Fixed 661-sized cache, one new high-ranked sample enters, one lower sample
# is classified sampled but doesn't survive the heap bound.
gs=8000;ps=39;p=(999,1000,0,8000)
o=[(i+2000,900-i if i<39 else 0,0,8000) for i in range(79)]
c=[(i+1,i+1,0,7000+i) for i in range(661)]
chunks.append(f'''test "full cache retains only largest 661 keys" {{
    {decl("p",p)}
    let others: Vec<Candidate>={arr(o)}
    let cache = full_cache(661)
'''+assertion(gs,ps,p,o,c,f"mainnet_from_cache({gs},{ps},p,others,cache)")+"}")
gs=8000;ps=0;p=(999,1000,0,8000)
o=[(i+2000,900-i,0,8000) for i in range(247)]
chunks.append(f'''test "248 total mergeset allowed and Testnet10 matches" {{
    {decl("p",p)}
    let others: Vec<Candidate>={arr(o)}
'''+assertion(gs,ps,p,o,[],f"testnet10_from_cache({gs},{ps},p,others,[])")+"}")
chunks.append('''test "mainnet genesis special case" {
    let .Some(r)=mainnet_from_cache(1,1312860,genesis_block(true),[],[]) else { assert false; return }
    assert r.daa_score==1312860
    assert r.eligible_count==0 && r.window.len()==0 && r.sampled_ids.len()==0
    assert r.non_daa_ids==[main_genesis()]
}
test "testnet10 genesis special case" {
    let .Some(r)=testnet10_from_cache(1,0,genesis_block(false),[],[]) else { assert false; return }
    assert r.daa_score==0 && r.eligible_count==0 && r.window.len()==0
    assert r.non_daa_ids==[tn_genesis()]
}
test "malformed genesis context" {
    assert mainnet_from_cache(1,0,genesis_block(true),[],[]) is .None
    assert testnet10_from_cache(1,0,genesis_block(false),[candidate(2,1,0,1)],[]) is .None
    assert mainnet_from_cache(1,1312860,genesis_block(true),[],[candidate(2,1,0,1)]) is .None
}
test "reject current merge and cache size excess" {
    assert mainnet_from_cache(10000,1000,candidate(999,1000,0,99),full_cache(248),[]) is .None
    assert mainnet_from_cache(10000,1000,candidate(999,1000,0,99),[],full_cache(662)) is .None
}
test "reject duplicate anywhere in union" {
    let p=candidate(1,5,0,5)
    let x=candidate(2,6,0,5)
    let y=candidate(3,7,0,5)
    assert mainnet_from_cache(10,0,p,[duplicate(p)],[]) is .None
    assert mainnet_from_cache(10,0,p,[duplicate(x),duplicate(x)],[]) is .None
    assert mainnet_from_cache(10,0,p,[duplicate(x)],[duplicate(x)]) is .None
    assert mainnet_from_cache(10,0,p,[duplicate(x)],[duplicate(p)]) is .None
    assert mainnet_from_cache(10,0,p,[duplicate(x)],[duplicate(y),duplicate(y)]) is .None
}
test "reject malformed byte widths and origin IDs" {
    let p=candidate(1,5,0,5)
    let c=candidate(2,6,0,5)
    c.block_id=[]
    assert mainnet_from_cache(10,0,p,[duplicate(c)],[]) is .None
    c.block_id=Vec.filled(32,254u8)
    assert mainnet_from_cache(10,0,c,[],[]) is .None
    c.block_id=Vec.filled(32,0u8)
    assert mainnet_from_cache(10,0,p,[],[duplicate(c)]) is .None
    c.block_id=Vec.filled(32,1u8)
    c.blue_work_be=[1]
    assert mainnet_from_cache(10,0,p,[duplicate(c)],[]) is .None
}
test "reject uint64 score overflow only when eligible blocks" {
    assert mainnet_from_cache(1,std.u64.MAX,candidate(1,1,0,0),[],[]) is .None
}
''')
dest=Path(__file__).with_name("candidate_tests.blood")
s="\n\n".join(chunks)+"\n"
args=argparse.ArgumentParser()
args.add_argument("--check",action="store_true")
if args.parse_args().check:
 assert dest.read_text()==s
 print("fixtures match")
else: dest.write_text(s)
