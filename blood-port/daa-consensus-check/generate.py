"""Independent heap + integer oracle for a supplied current TN10 DAA context."""
from pathlib import Path
import heapq
import random
import argparse
ACT=88657000
GEN=0x1e7fffff
CAP=(1<<255)-1
BASE=1700000000000

# record id, work, hi work byte, blue score, DAA score, time, bits
def key(r): return ((r[2]<<184)+r[1],r[0].to_bytes(8,"little")+bytes(24))
def decode(b):
 e,m=b>>24,b&0xffffff
 if e<=3: m >>= 8*(3-e); shift=0
 else: shift=8*(e-3)
 return (m<<shift)%(1<<256) if m<=0x7fffff else 0
def encode(x):
 n=(x.bit_length()+7)//8
 m=x<<(8*(3-n)) if n<=3 else x>>(8*(n-3))
 if m&0x800000:m>>=8;n+=1
 return n<<24|m
def oracle(gs,parent,others,cache):
 ps=parent[4]
 ordered=[parent]+heapq.nlargest(len(others),others,key=key)
 threshold=max(0,gs-26440)
 eligible=[r for r in ordered if r[3]>=threshold]
 non_daa=[r[0] for r in ordered if r[3]<threshold]
 samples=[r for i,r in enumerate(eligible,1) if (ps+i)%40==0]
 window=heapq.nlargest(661,cache+samples,key=key)
 score=ps+len(eligible)
 if len(window)<150: bits=parent[-1]; removed=None
 else:
  removed=min(window,key=lambda r:(r[-2],key(r)))
  avg=sum(decode(r[-1]) for r in window if r!=removed)//(len(window)-1)
  measured=max(1,max(r[-2] for r in window)-removed[-2])
  adjusted=min(CAP,(avg*measured)//(4000*(len(window)-1)))
  bits=encode(adjusted)
 return score,bits,len(window)<150,[r[0] for r in samples],non_daa,[r[0] for r in window],[] if removed is None else [removed[0]]

def rect(r):return "record("+",".join(map(str,r))+")"
def array(rows):return "["+",".join(map(rect,rows))+"]"
def verify(gs,parent,others,cache,call,declared_score=None,declared_bits=None):
 score,bits,fallback,samples,non_daa,window,removed=oracle(gs,parent,others,cache)
 ds=score if declared_score is None else declared_score
 db=bits if declared_bits is None else declared_bits
 score_ok=str(ds==score).lower(); bits_ok=str(db==bits).lower(); passed=str(ds==score and db==bits).lower()
 return f'''    let .Some(result) = check_tn10({gs},{ds},{db},{call},true) else {{ assert false; return }}
    assert result.passed=={passed}
    assert result.score_matches=={score_ok}
    assert result.bits_match=={bits_ok}
    assert result.expected_daa_score=={score}
    assert result.expected_bits=={bits}
    assert result.used_fallback=={str(fallback).lower()}
    assert !result.genesis_parent
    assert ids(result.sampled_ids)=={samples}
    assert ids(result.non_daa_ids)=={non_daa}
    assert ids(result.window_ids)=={window}
    assert optional_id(result.excluded_min_id)=={removed}
'''

chunks=['''// Generated public synthetic records, independent Python formula.
namespace kaspa.daa_consensus

fn record(id:u64,work:u64,hi:u8,blue:u64,score:u64,time:u64,bits:u32)->TrustedRecord {
    let h: Vec<u8>=Vec.filled(32,0u8)
    let w: Vec<u8>=Vec.filled(24,0u8)
    w[0]=hi
    for i in 0..8 {
        h[i]=((id>>(8*i))&255).to_u8()
        w[23-i]=((work>>(8*i))&255).to_u8()
    }
    TrustedRecord {block_id:move h,blue_work_be:move w,blue_score:blue,daa_score:score,timestamp_ms:time,bits:bits}
}
fn copy_record(r: TrustedRecord) -> TrustedRecord {
    TrustedRecord {block_id:bytes_copy(r.block_id),blue_work_be:bytes_copy(r.blue_work_be),
          blue_score:r.blue_score,daa_score:r.daa_score,timestamp_ms:r.timestamp_ms,bits:r.bits}
}
fn id(h:Vec<u8>)->u64 {
    let n:u64=0
    for i in 0..8 { n=n|(h[i].to_u64()<<(8*i)) }
    n
}
fn ids(v: Vec<Vec<u8>>)->Vec<u64> {
    let out: Vec<u64>=[]
    for h in v { out.push(id(h)) }
    out
}
fn optional_id(h: Vec<u8>)->Vec<u64> {
    if h.len()==0 { return [] }
    [id(h)]
}
fn cache_rows(count:u64,bits:u32)->Vec<TrustedRecord> {
    let out: Vec<TrustedRecord>=[]
    for i in 0..count { out.push(record(i+1,i+1,0,10000+i,88657000+i,1700000000000+4000*i,bits)) }
    out
}
fn genesis()->TrustedRecord {
    TrustedRecord {block_id:genesis_id(), blue_work_be:Vec.filled(24,0u8),blue_score:0,daa_score:0,timestamp_ms:0x17c5f62fbb6,bits:0x1e7fffff}
}
''']
b=0x1d02ca33
gs=10000
p=(999,999,0,10000,ACT+39,BASE,b)
cases=[("phase boundary exact activation",10000,(999,999,0,10000,ACT,BASE,b),[],[]),
       ("single parent sample below minimum",gs,p,[],[]),
       ("raw startup compact bits preserved",gs,(999,999,0,10000,ACT+39,BASE,0x1d0001ab),[],[]),
       ("threshold and ordering feed sampled headers",30000,(999,999,0,10000,ACT+38,BASE,b),
        [(11,999,0,3500,ACT+1,BASE-1000,b),(22,998,0,3560,ACT+2,BASE-500,b),
         (33,997,0,3560,ACT+3,BASE-250,b)],[])]
rng=random.Random(41102)
for i in range(14):
 gs=30000+i
 parent=(999,999,255,9000+i,ACT+10*i+39,BASE+i,b)
 others=[(2000+j,rng.randrange(1<<64),rng.randrange(255),rng.randrange(3400,4000),ACT+10*i,BASE-j,b) for j in range(20)]
 cache=[(1+j,j+1,0,9000+j,ACT+j,BASE-4000*j,b) for j in range(8)]
 cases.append((f"synthetic trusted context {i}",gs,parent,others,cache))
for label,gs,parent,others,cache in cases:
 chunks.append(f'''test "{label}" {{
    let p = {rect(parent)}
    let o: Vec<TrustedRecord>={array(others)}
    let c: Vec<TrustedRecord>={array(cache)}
'''+verify(gs,parent,others,cache,"p,o,c")+"}")
# Exact 150 threshold transition and 661 full window after adding one sampled parent.
for n in (149,661):
 parent=(9999,1000,0,12000,ACT+999,BASE+4000*n,b)
 cache=[(i+1,i+1,0,10000+i,ACT+i,BASE+4000*i,b) for i in range(n)]
 if n==661: parent=parent[:-2]+(2**64-1,b)
 chunks.append(f'''test "composed sampled window {n} inherited" {{
    let p = {rect(parent)}
    let c=cache_rows({n},{b})
'''+verify(12000,parent,[],cache,"p,[],c")+"}")
# Numeric agreement + mismatch independently, full path including minimum timestamp.
parent=(9999,1000,0,12000,ACT+999,BASE+4000*149,b)
cache=[(i+1,i+1,0,10000+i,ACT+i,BASE+4000*i,b) for i in range(149)]
score,expected,*_=oracle(12000,parent,[],cache)
for label,ds,db in (("reject wrong DAA score",score-1,expected),("reject wrong bits",score,expected^1),("reject both",ACT-1,expected^1)):
 chunks.append(f'''test "{label}" {{
    let p = {rect(parent)}
    let c=cache_rows(149,{b})
'''+verify(12000,parent,[],cache,"p,[],c",ds,db)+"}")
chunks.append(f'''test "TN10 exact genesis fallback is not mainnet" {{
    let p=genesis()
    let .Some(r)=check_tn10(1,0,0x1e7fffff,p,[],[],false) else {{assert false;return}}
    assert r.passed && r.score_matches && r.bits_match && r.used_fallback && r.genesis_parent
    assert r.expected_daa_score==0 && r.expected_bits==0x1e7fffff
    assert r.non_daa_ids==[genesis_id()] && r.window_ids.len()==0 && r.sampled_ids.len()==0
    let .Some(wrong)=check_tn10(1,0,486722099,p,[],[],true) else {{assert false;return}}
    assert !wrong.passed && wrong.score_matches && !wrong.bits_match
}}
test "reject altered genesis fields or non direct child context" {{
    let p=genesis()
    assert check_tn10(2,0,0x1e7fffff,p,[],[],false) is .None
    assert check_tn10(1,0,0x1e7fffff,p,[record(1,1,0,1,{ACT},1,{b})],[],true) is .None
    p.timestamp_ms+=1
    assert check_tn10(1,0,0x1e7fffff,p,[],[],true) is .None
}}
test "reject missing cache or activation-crossing context" {{
    let p=record(999,1000,0,12000,{ACT},1,{b})
    assert check_tn10(12000,{ACT+1},{b},p,[],[],false) is .None
    let old=record(998,999,0,11999,{ACT-1},1,{b})
    assert check_tn10(12000,{ACT},{b},old,[],[],true) is .None
    assert check_tn10(12000,{ACT+1},{b},p,[],[copy_record(old)],true) is .None
    assert check_tn10(12000,{ACT+1},{b},p,[copy_record(old)],[],true) is .None
}}
test "reject degenerate adjusted zero even on matching claim" {{
    let p=record(999,1000,0,12000,{ACT+39},5,0x01010000)
    let c=cache_rows(149,0x01010000)
    for i in 0..149 {{ c[i].timestamp_ms=5 }}
    assert check_tn10(12000,{ACT+40},0,p,[],c,true) is .None
}}
test "reject invalid trusted metadata or duplicate IDs" {{
    let p=record(999,1000,0,12000,{ACT},1,{b})
    assert check_tn10(12000,{ACT+1},{b},p,[copy_record(p)],[],true) is .None
    assert check_tn10(12000,{ACT+1},{b},p,[],[copy_record(p)],true) is .None
    let bad=record(2,2,0,10000,{ACT},1,0)
    assert check_tn10(12000,{ACT+1},{b},p,[copy_record(bad)],[],true) is .None
    bad.bits=0x23000000
    assert check_tn10(12000,{ACT+1},{b},p,[],[copy_record(bad)],true) is .None
    bad.bits={b}
    bad.blue_work_be=[]
    assert check_tn10(12000,{ACT+1},{b},p,[copy_record(bad)],[],true) is .None
    bad.blue_work_be=Vec.filled(24,0u8)
    bad.block_id=[]
    assert check_tn10(12000,{ACT+1},{b},p,[],[copy_record(bad)],true) is .None
    p.bits=0
    assert check_tn10(12000,{ACT+1},{b},p,[],[],true) is .None
}}
''')
dest=Path(__file__).with_name("check_tests.blood")
s="\n\n".join(chunks)+"\n"
p=argparse.ArgumentParser();p.add_argument("--check",action="store_true")
if p.parse_args().check:
 assert dest.read_text()==s
 print("fixtures match")
else:dest.write_text(s)
