"""Independent PMT sampling/heap/median arithmetic; synthetic public summaries."""
from pathlib import Path
import argparse
import heapq
import random
BASE=1700000000000
BOUND=27
MAX=(1<<64)-1
MAIN_DAA=1312860
MAIN_TIME=1637609671037
TN_TIME=0x17c5f62fbb6
# tuple id,work,blue,daa,time. id=0 genesis, -1 origin sentinel
def key(r):return (r[1],r[0].to_bytes(8,"little")+bytes(24))
def samples(s):
 b,p,others=s
 k=max(0,b[2]-26440)
 eligible=[r for r in [p]+sorted(others,key=key,reverse=True) if r[2]>=k]
 assert b[3]==p[3]+len(eligible)
 return [r for i,r in enumerate(eligible,1) if (p[3]+i)%100==0]
def aggregate(window,fallback,visits,rows,reason):
 times=sorted(r[4] for r in window)
 width=min(len(times),11)
 end=(len(times)+width+1)//2
 center=times[end-width:end]
 p=(sum(center)+width//2)//width if width else fallback
 assert sum(center)+width//2<=MAX
 return p,not width,center,[r[0] for r in window],visits,rows,reason
def cache_oracle(s,cache):
 b,p,others=s
 if p[0]==0:return aggregate([],p[4],1,1,"Genesis")
 return aggregate(heapq.nlargest(BOUND,cache+samples(s),key=key),p[4],1,1+len(others),"Cache")
def chain_oracle(steps):
 b,p,other=steps[0]
 if p[0]==0:return aggregate([],p[4],1,1,"Genesis")
 fallback=p[4];heap=[];rows=1+len(other)
 def can(r):return len(heap)<BOUND or key(r)>=heap[0][0]
 def add(r):
  if not can(r):return False
  if len(heap)==BOUND:heapq.heapreplace(heap,(key(r),r))
  else:heapq.heappush(heap,(key(r),r))
  return True
 for r in samples(steps[0]):add(r)
 for i,s in enumerate(steps[1:],1):
  b,p,others=s
  if p[0]==0:reason="Genesis"
  elif p[0]==-1:
   assert len(heap)==BOUND
   reason="FullAtOrigin"
  elif not can(p):reason="WorkCutoff"
  else:
   rows+=1+len(others)
   for r in samples(s):
    if not add(r):break
   continue
  return aggregate([r for _,r in sorted(heap,reverse=True)],fallback,i+1,rows,reason)
 raise ValueError("incomplete")
def record(r):return "record("+",".join(map(str,r))+")"
def arr(rs):return "["+",".join(map(record,rs))+"]"
def assert_result(oracle,call):
 pm,fallback,center,ids,visited,rows,reason=oracle
 return f'''    let .Some(r)={call} else {{assert false;return}}
    assert r.timestamp_ms=={pm}
    assert r.selected_parent_fallback=={str(fallback).lower()}
    assert r.centered_frame=={center}
    assert window_ids(r.window)=={ids}
    assert r.visited_snapshots=={visited} && r.processed_rows=={rows}
    assert r.reason is .{reason}
    assert !passes_lower_bound(r,{pm})
    assert passes_lower_bound(r,{pm+1})
'''

src=['''// Generated using independent Python heap and integer oracle, synthetic records.
namespace kaspa.pmt_window

fn record(id:u64,work:u64,blue:u64,daa:u64,time:u64)->Record {
    let h:Vec<u8>=Vec.filled(32,0u8)
    let w:Vec<u8>=Vec.filled(24,0u8)
    for i in 0..8 {h[i]=((id>>(8*i))&255).to_u8();w[23-i]=((work>>(8*i))&255).to_u8()}
    Record {block_id:move h,blue_work_be:move w,blue_score:blue,daa_score:daa,timestamp_ms:time}
}
fn genesis(main:bool)->Record {
    Record {block_id:if main {main_genesis()} else {tn_genesis()},blue_work_be:Vec.filled(24,0u8),
        blue_score:0,daa_score:if main {1312860} else {0},timestamp_ms:if main {1637609671037} else {0x17c5f62fbb6}}
}
fn origin()->Record {
    Record {block_id:Vec.filled(32,254u8),blue_work_be:Vec.filled(24,0u8),blue_score:0,daa_score:0,timestamp_ms:0}
}
fn snapshot(b:Record,p:Record,others:Vec<Record>)->Snapshot {
    let o:Vec<Record>=[]
    for r in others {o.push(copy_record(r))}
    Snapshot {block:copy_record(b),selected_parent:copy_record(p),mergeset_without_parent:move o}
}
fn id(h:Vec<u8>)->u64 {
    let x:u64=0
    for i in 0..8 {x=x|(h[i].to_u64()<<(8*i))}
    x
}
fn window_ids(window:Vec<Record>)->Vec<u64> {
    let out:Vec<u64>=[]
    for r in window {out.push(id(r.block_id))}
    out
}
fn genesis_walk(main:bool)->Vec<Snapshot> {
    let g=genesis(main)
    let base=g.daa_score
    let b=record(1,100,1,base,1700000000000)
    let m=record(2,200,70,base+70,1700000007000)
    let t=record(3,300,115,base+115,1700000011500)
    let lower:Vec<Record>=[]
    let upper:Vec<Record>=[]
    for i in 0..69 {lower.push(record(100+i,99-i,1,base,1700000000000+i*10))}
    for i in 0..44 {upper.push(record(200+i,199-i,70,base+70,1700000007000+i*10))}
    [snapshot(t,m,upper),snapshot(m,b,lower),snapshot(b,g,[])]
}
fn dense(n:u64,origin_tail:bool)->Vec<Snapshot> {
    let out:Vec<Snapshot>=[]
    for i in 0..n {
        let b=record(i+1,1000000-i*1000,500000-i,100000000-247*i,1700000000000-10000*i)
        let p=record(i+2,1000000-(i+1)*1000,500000-i-1,100000000-247*(i+1),1700000000000-10000*(i+1))
        let other:Vec<Record>=[]
        if origin_tail && i==n-1 {out.push(snapshot(b,origin(),[]))}
        else {
            for j in 0..247 {
                other.push(record(100000+i*248+j,1000000-(i+1)*1000-1-j,if j==0 {0} else {500000-i-2},p.daa_score,1700000000000-10000*(i+1)-j))
            }
            out.push(snapshot(b,p,other))
        }
    }
    out
}
''']
def case(name,b,p,others,cache):
 s=(b,p,others)
 return f'''test "{name}" {{
    let s=snapshot({record(b)},{record(p)},{arr(others)})
    let c:Vec<Record>={arr(cache)}
'''+assert_result(cache_oracle(s,cache),'testnet10_from_cache(s,c,true)')+"}"
# Explicit small, upper center, even rounding and full cache with no sampling.
for count in (0,1,2,10,11,12,26,27):
 p=(999,1000,100,100000,BASE)
 b=(1000,1001,101,100001,BASE+1)
 cache=[(i+1,i+1,90,99900-i,BASE+100*((i*7)%31)+i) for i in range(count)]
 src.append(case(f"cache aggregate width {count}",b,p,[],cache))
# Upper center with [0..11] yields 6 instead of 5; two frame half-up yields 11.
for timestamps in ([10,11], list(range(12))):
 p=(999,1000,100,100000,BASE); b=(1000,1001,101,100001,BASE+1)
 cache=[(i+1,i+1,90,99900-i,t) for i,t in enumerate(timestamps)]
 src.append(case(f"centered rounding {len(timestamps)}",b,p,[],cache))
# Boundary: threshold DAA26440, not PMT2700, and rate100 not 40.
p=(999,1000,28000,100099,BASE)
b=(1000,1001,30000,100102,BASE+2)
others=[(10,998,3559,100090,BASE-100),(11,997,3560,100090,BASE-90),(12,996,20000,100090,BASE-80)]
cache=[(i+1,i+1,50,99900-i,BASE-4000*i) for i in range(27)]
# Avoid identity overlap with others.
cache=[(i+50,i+50,50,99900-i,BASE-4000*i) for i in range(27)]
src.append(case("current eligibility uses DAA size not PMT and parent enters full cache",b,p,others,cache))
# Parent non-eligible, index skips stale. This synthetic score configuration is
# arithmetic-level only, with ordering/width guards still exercised.
p=(999,1000,3559,100098,BASE)
b=(1000,1001,30000,100101,BASE+1)
others=[(22,999,3560,100097,BASE-10),(23,998,3559,100097,BASE-20),
        (24,997,3560,100097,BASE-30),(25,996,3561,100097,BASE-40)]
src.append(case("noneligible parent and others skip sampling index",b,p,others,[]))
rng=random.Random(83421)
for k in range(16):
 p=(999,1000,1000,100000+rng.randrange(100),BASE)
 others=[(2000+j,999-j,rng.randrange(900,1000),100000,BASE+rng.randrange(10000)) for j in range(20)]
 b=(1000,1001,1050,p[3]+21,BASE+1)
 cache=[(i+1,i+1,900,99900-i,BASE+rng.randrange(20000)) for i in range(rng.randrange(28))]
 src.append(case(f"random cache sample {k}",b,p,others,cache))
for main in (False,True):
 base=MAIN_DAA if main else 0
 g=(0,0,0,base,MAIN_TIME if main else TN_TIME)
 b=(1,100,1,base,BASE)
 m=(2,200,70,base+70,BASE+7000)
 t=(3,300,115,base+115,BASE+11500)
 low=[(100+i,99-i,1,base,BASE+i*10) for i in range(69)]
 up=[(200+i,199-i,70,base+70,BASE+7000+i*10) for i in range(44)]
 steps=[(t,m,up),(m,b,low),(b,g,[])]
 src.append(f'test "{"mainnet" if main else "tn10"} walk genesis" {{\n'+assert_result(chain_oracle(steps),f'{"mainnet" if main else "testnet10"}_reconstruct(genesis_walk({str(main).lower()}))')+"}")
# Full current window with one below-threshold member each mergeset.
def dense(n):
 out=[]
 for i in range(n):
  b=(i+1,1000000-i*1000,500000-i,100000000-247*i,BASE-10000*i)
  p=(i+2,1000000-(i+1)*1000,500000-i-1,100000000-247*(i+1),BASE-10000*(i+1))
  o=[(100000+i*248+j,p[1]-1-j,0 if j==0 else p[2]-1,p[3],p[4]-j) for j in range(247)]
  out.append((b,p,o))
 return out
steps=dense(20);a=chain_oracle(steps);stop=a[4]
src.append('test "full 27 window work cutoff" {\n'+assert_result(a,'testnet10_reconstruct(dense(20,false))')+"}")
b,p,o=steps[stop-1]
steps[stop-1]=(b,(-1,0,0,0,0),[])
src.append('test "full 27 window origin boundary" {\n'+assert_result(chain_oracle(steps[:stop]),f'testnet10_reconstruct(dense({stop},true))')+"}")
src.append('''test "exact TN10 genesis fallback" {
    let g=genesis(false)
    let s=snapshot(record(1,100,1,0,1700000000000),g,[])
    let .Some(r)=testnet10_from_cache(s,[],false) else {assert false;return}
    assert r.timestamp_ms==0x17c5f62fbb6 && r.selected_parent_fallback && r.reason is .Genesis
    assert r.window.len()==0 && r.centered_frame.len()==0
}
test "exact mainnet genesis fallback" {
    let g=genesis(true)
    let s=snapshot(record(1,100,1,1312860,1700000000000),g,[])
    let .Some(r)=mainnet_reconstruct([s]) else {assert false;return}
    assert r.timestamp_ms==1637609671037 && r.selected_parent_fallback && r.reason is .Genesis
}
test "empty selected-parent walk fallback" {
    let g=genesis(false)
    let b=record(1,100,1,0,1700000000001)
    let t=record(2,200,2,1,1700000000002)
    let .Some(r)=testnet10_reconstruct([snapshot(t,b,[]),snapshot(b,g,[])]) else {assert false;return}
    assert r.timestamp_ms==1700000000001 && r.selected_parent_fallback && r.reason is .Genesis
}
test "reject missing or duplicate PMT cache" {
    let p=record(9,100,2,100,1000)
    let s=snapshot(record(10,200,3,101,1001),p,[])
    assert testnet10_from_cache(s,[],false) is .None
    assert testnet10_from_cache(s,[copy_record(p)],true) is .None
    let c=record(1,1,1,99,900)
    assert testnet10_from_cache(s,[copy_record(c),copy_record(c)],true) is .None
    let excess:Vec<Record>=[]
    for i in 0..28 {excess.push(record(100+i,i+1,1,90,900))}
    assert testnet10_from_cache(s,excess,true) is .None
}
test "reject overflow in centered sum and rounding" {
    let p=record(9,100,2,100,1000)
    let s=snapshot(record(10,200,3,101,1001),p,[])
    assert testnet10_from_cache(s,[record(1,1,1,90,std.u64.MAX),record(2,2,1,91,1)],true) is .None
    assert testnet10_from_cache(s,[record(1,1,1,90,std.u64.MAX-1),record(2,2,1,91,1)],true) is .None
}
test "reject incomplete chain or underfilled origin" {
    let s=genesis_walk(false)
    s.truncate(2)
    assert testnet10_reconstruct(s) is .None
    let t=genesis_walk(false)
    t[2].selected_parent=origin()
    assert testnet10_reconstruct(t) is .None
}
test "reject broken timestamp linkage or score" {
    let s=genesis_walk(false)
    s[1].block.timestamp_ms+=1
    assert testnet10_reconstruct(s) is .None
    let t=genesis_walk(false)
    t[0].block.daa_score+=1
    assert testnet10_reconstruct(t) is .None
}
test "reject duplicate ancestor merge identity" {
    let s=genesis_walk(false)
    s[0].mergeset_without_parent[0].block_id=bytes_copy(s[1].mergeset_without_parent[0].block_id)
    assert testnet10_reconstruct(s) is .None
}
test "reject invalid genesis metadata" {
    let g=genesis(false)
    g.timestamp_ms+=1
    assert testnet10_from_cache(snapshot(record(1,100,1,0,1700000000000),g,[]),[],true) is .None
}
''')
dest=Path(__file__).with_name("pmt_tests.blood")
text="\n\n".join(src)+"\n"
p=argparse.ArgumentParser();p.add_argument("--check",action="store_true")
if p.parse_args().check:
 assert dest.read_text()==text
 print("fixture match; dense real-size stop",stop)
else:dest.write_text(text)
