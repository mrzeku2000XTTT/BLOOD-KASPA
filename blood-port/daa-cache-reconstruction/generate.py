"""Independent heap-based cache-miss oracle with synthetic linked snapshots."""
from pathlib import Path
import argparse
import heapq
MAIN=1312860
BOUND=661
RATE=40
GEN=0
ORIGIN=-1

# (ID, work, score) all synthetic except public genesis sentinel.
def key(c):return (c[1],c[0].to_bytes(8,"little")+bytes(24))
def summaries(s):
 block,bd,parent,pd,others=s
 eligible=[c for c in [parent]+sorted(others,key=key,reverse=True) if c[2]>=max(0,block[2]-26440)]
 excluded=[c[0] for c in [parent]+sorted(others,key=key,reverse=True) if c[2]<max(0,block[2]-26440)]
 samples=[c for i,c in enumerate(eligible,1) if (pd+i)%RATE==0]
 return pd+len(eligible),samples,excluded

def oracle(steps,gen_score,bound=BOUND):
 block,bd,parent,pd,others=steps[0]
 if parent[0]==GEN:return gen_score,[],[GEN],[],1,1,"Genesis"
 root,sample,excl=summaries(steps[0])
 assert root==bd
 heap=[];rows=len(others)+1
 def can(c):return len(heap)<bound or key(c)>=heap[0][0]
 def add(c):
  if not can(c):return False
  if len(heap)==bound:heapq.heapreplace(heap,(key(c),c))
  else:heapq.heappush(heap,(key(c),c))
  return True
 for c in sample:add(c)
 for i,step in enumerate(steps[1:],1):
  block,bd,parent,pd,others=step
  if parent[0]==GEN: reason="Genesis"
  elif parent[0]==ORIGIN:
   assert len(heap)==bound
   reason="FullAtOrigin"
  elif not can(parent):reason="WorkCutoff"
  else:
   score,samp,_=summaries(step)
   assert score==bd
   rows+=1+len(others)
   for c in samp:
    if not add(c):break
   continue
  return root,[c[0] for c in sample],excl,[c[0] for _,c in sorted(heap,reverse=True)],i+1,rows,reason
 raise ValueError("incomplete")

def small(gen_score):
 g=(GEN,0,0); b=(1,100,1); m=(2,200,50); t=(3,300,75)
 lower=[(100+i,99-i,1) for i in range(49)]
 upper=[(200+i,199-i,50) for i in range(24)]
 return [(t,gen_score+75,m,gen_score+50,upper),(m,gen_score+50,b,gen_score,lower),(b,gen_score,g,gen_score,[])]

def dense(origin_tail=False,bound=BOUND):
 # Each processed mergeset has exactly 247 eligible entries (one low-score
 # exclusion) and a larger selected parent. Synthetic current blue scores
 # keep the threshold above the stale record but below all eligible rows.
 out=[]
 for i in range(112):
  b=(i+1,1000000-i*1000,500000-i)
  p=(i+2,1000000-(i+1)*1000,500000-i-1)
  ds=100000000-247*i;ps=ds-247
  others=[(100000+i*248+j,p[1]-1-j,0 if j==0 else p[2]-1) for j in range(247)]
  out.append((b,ds,p,ps,others))
 _,_,_,_,visits,_,_=oracle(out,0,bound)
 if origin_tail:
  b,bd,p,pd,others=out[visits-1]
  out[visits-1]=(b,bd,(ORIGIN,0,0),0,[])
  out=out[:visits]
 return out,visits

def assertion(steps,call,gen_score,bound=BOUND):
 score,samples,excluded,window,visited,rows,reason=oracle(steps,gen_score,bound)
 return f'''    let .Some(r)={call} else {{ assert false; return }}
    assert r.daa_score=={score}
    assert ids(r.current_sampled_ids)=={samples}
    assert ids(r.non_daa_ids)=={excluded}
    assert window_ids(r.window)=={window}
    assert r.visited_snapshots=={visited}
    assert r.processed_rows=={rows}
    assert r.reason is .{reason}
'''

d,stop=dense(False)
e,stop2=dense(True)
assert stop==stop2
print("dense expected stops:",stop,"snapshots; full origin",stop2)

tests=['''// Generated using independent Python bounded heap oracle.
namespace kaspa.daa_candidates
fn make(id:u64,work:u64,score:u64)->Candidate {
    let h:Vec<u8>=Vec.filled(32,0u8)
    let w:Vec<u8>=Vec.filled(24,0u8)
    for i in 0..8 { h[i]=((id>>(8*i))&255).to_u8(); w[23-i]=((work>>(8*i))&255).to_u8() }
    Candidate {block_id:move h,blue_work_be:move w,blue_score:score}
}
fn gen(main:bool)->Candidate {
    Candidate {block_id:if main {main_genesis()} else {tn_genesis()},blue_work_be:Vec.filled(24,0u8),blue_score:0}
}
fn origin()->Candidate {
    Candidate {block_id:Vec.filled(32,254u8),blue_work_be:Vec.filled(24,0u8),blue_score:0}
}
fn id(h:Vec<u8>)->u64 {
    let n:u64=0
    for i in 0..8 { n=n|(h[i].to_u64()<<(8*i)) }
    n
}
fn ids(hashes:Vec<Vec<u8>>)->Vec<u64> {
    let out:Vec<u64>=[]
    for h in hashes { out.push(id(h)) }
    out
}
fn window_ids(w:Vec<Candidate>)->Vec<u64> {
    let out:Vec<u64>=[]
    for c in w { out.push(id(c.block_id)) }
    out
}
fn step(b:Candidate,bd:u64,p:Candidate,pd:u64,others:Vec<Candidate>)->Snapshot {
    let o:Vec<Candidate>=[]
    for c in others { o.push(duplicate(c)) }
    Snapshot {block:duplicate(b),block_daa_score:bd,selected_parent:duplicate(p),parent_daa_score:pd,mergeset_without_parent:move o}
}
fn small(main:bool)->Vec<Snapshot> {
    let score=if main {1312860u64} else {0u64}
    let g=gen(main)
    let b=make(1,100,1)
    let m=make(2,200,50)
    let t=make(3,300,75)
    let lower:Vec<Candidate>=[]
    let upper:Vec<Candidate>=[]
    for i in 0..49 { lower.push(make(100+i,99-i,1)) }
    for i in 0..24 { upper.push(make(200+i,199-i,50)) }
    [step(t,score+75,m,score+50,upper),step(m,score+50,b,score,lower),step(b,score,g,score,[])]
}
fn dense(n:u64,origin_tail:bool)->Vec<Snapshot> {
    let out:Vec<Snapshot>=[]
    for i in 0..n {
        let b=make(i+1,1000000-i*1000,500000-i)
        let p=make(i+2,1000000-(i+1)*1000,500000-i-1)
        let ds=100000000-247*i
        let others:Vec<Candidate>=[]
        if origin_tail && i==n-1 {
            out.push(step(b,ds,origin(),0,[]))
        } else {
            for j in 0..247 {
                others.push(make(100000+i*248+j,1000000-(i+1)*1000-1-j,if j==0 {0} else {500000-i-2}))
            }
            out.push(step(b,ds,p,ds-247,others))
        }
    }
    out
}
''']
for main in (True,False):
 st=small(MAIN if main else 0)
 tests.append(f'test "{"mainnet" if main else "testnet10"} walk to genesis" {{\n'+assertion(st,f'{"mainnet" if main else "testnet10"}_reconstruct(small({str(main).lower()}))',MAIN if main else 0)+"}")
full_tests=['namespace kaspa.daa_candidates',
'test "full window work cutoff with unused suffix" {\n'+assertion(d,'testnet10_reconstruct(dense(112,false))',0)+"}",
'test "full window origin trusted boundary" {\n'+assertion(e,f'testnet10_reconstruct(dense({stop},true))',0)+"}"]
small_dense,short_stop=dense(False,7)
small_dense=small_dense[:short_stop+1]
small_origin,short_stop2=dense(True,7)
tests.append('test "private bound seven work cutoff VM" {\n'+assertion(small_dense,f'rebuild(dense({short_stop+1},false),tn_genesis(),0,7)',0,7)+"}")
tests.append('test "private bound seven origin VM" {\n'+assertion(small_origin,f'rebuild(dense({short_stop2},true),tn_genesis(),0,7)',0,7)+"}")
tests.append('''test "direct genesis parent special case" {
    let .Some(r)=testnet10_reconstruct([step(make(1,100,1),0,gen(false),0,[])]) else {assert false;return}
    assert r.daa_score==0 && r.window.len()==0 && r.current_sampled_ids.len()==0
    assert r.non_daa_ids==[tn_genesis()]
    assert r.reason is .Genesis
    assert r.visited_snapshots==1 && r.processed_rows==1
}
test "start at origin or insufficient history rejected" {
    assert testnet10_reconstruct([]) is .None
    assert testnet10_reconstruct([step(make(1,100,1),0,origin(),0,[])]) is .None
    let s=small(false)
    s.truncate(2)
    assert testnet10_reconstruct(s) is .None
}
test "underfilled origin boundary rejected" {
    let s=small(false)
    s[2].selected_parent=origin()
    assert testnet10_reconstruct(s) is .None
}
test "reject broken link and stale score" {
    let s=small(false)
    s[1].block.block_id[1]=1
    assert testnet10_reconstruct(s) is .None
    let t=small(false)
    t[1].block_daa_score+=1
    assert testnet10_reconstruct(t) is .None
    let v=small(false)
    v[0].block_daa_score+=1
    assert testnet10_reconstruct(v) is .None
}
test "reject cross-ancestor duplicate mergeset" {
    let s=small(false)
    s[0].mergeset_without_parent[0].block_id=bytes_copy(s[1].mergeset_without_parent[0].block_id)
    assert testnet10_reconstruct(s) is .None
}
test "reject monotonicity and selected-parent highest violation" {
    let s=small(false)
    s[0].block.blue_work_be=bytes_copy(s[0].selected_parent.blue_work_be)
    assert testnet10_reconstruct(s) is .None
    let t=small(false)
    t[0].mergeset_without_parent[0].blue_work_be[0]=255
    assert testnet10_reconstruct(t) is .None
}
test "reject altered genesis context" {
    let s=small(false)
    s[2].parent_daa_score=1
    assert testnet10_reconstruct(s) is .None
}
''')
dest=Path(__file__).with_name("rebuild_tests.blood")
s="\n\n".join(tests)+"\n"
args=argparse.ArgumentParser()
args.add_argument("--check",action="store_true")
native_dest=dest.with_name("native_full_tests.blood.txt")
native_text="\n\n".join(full_tests)+"\n"
if args.parse_args().check:
 assert dest.read_text()==s and native_dest.read_text()==native_text
 print("fixtures match")
else:
 dest.write_text(s)
 native_dest.write_text(native_text)
