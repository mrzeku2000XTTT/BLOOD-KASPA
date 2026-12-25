"""Independent recursive reference for bounded moving-root operations.

The oracle uses explicit parent-path lists and recursive allocation; root
selection picks the eligible height by slicing, and reclamation computes
one donor and its entire walk-back plan from the path (rather than using
the Blood implementation's streaming loops).
"""
import argparse, copy, json, math, random
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]
SOURCE=HERE.parents[1]/"testing/integration/testdata"
OUT=HERE/"oracle_tests.blood"
MAX=2**64-1

def sz(i): return i[1]-i[0]+1
def encl(a,b):return a[0]<=b[0] and b[1]<=a[1]
def weightsplit(lo,hi,nums):
    slack=hi-lo+1-sum(nums)
    assert slack>=0
    weights=[2.0**(n-max(nums)) for n in nums]
    denom=sum(weights);left=slack
    for j,n in enumerate(nums):
        # Match Rust normalization order: multiply after division.
        r=slack*(weights[j]/denom)
        count=left if j==len(nums)-1 else min(left,math.floor(r)+int(r-math.floor(r)>=0.5))
        yield lo,lo+n+count-1
        lo+=n+count;left-=count
    assert lo==hi+1

class Model:
    def __init__(self,cap,depth,slack,start=1):
        self.p=[None];self.cs=[[]];self.iv=[(start,start+cap-1)];self.depth=depth;self.slack=slack;self.root=0
        self.stats=[0]*6;self.h=[0];self.cap=cap
    def chain(self,row):
        a=[row]
        while a[-1]:a.append(self.p[a[-1]])
        return a[::-1]
    def size(self,row):return 1+sum(self.size(c) for c in self.cs[row])
    def propagate(self,row):
        a,b=self.iv[row]
        assert a>0 and b<MAX and sz((a,b))>=self.size(row)
        kids=self.cs[row]
        if not kids:return
        for c,iv in zip(kids,weightsplit(a,b-1,[self.size(c) for c in kids])):
            self.iv[c]=iv;self.propagate(c)
    def slack_at(self,row,before):
        a,b=self.iv[row];kids=self.cs[row]
        if not kids:return b-a
        if before:return self.iv[kids[0]][0]-a
        return b-self.iv[kids[-1]][1]-1
    def validate(self):
        for row,iv in enumerate(self.iv):
            assert 0<iv[0]<=iv[1]<MAX
            for a,b in zip(self.cs[row],self.cs[row][1:]):assert self.iv[a][1]+1==self.iv[b][0]
            for c in self.cs[row]:assert encl(iv,self.iv[c]) and iv[1]>self.iv[c][1]
        for row in range(len(self.p)):
            ch=self.chain(row)
            assert [i for i in range(len(self.p)) if encl(self.iv[i],self.iv[row])]==ch
    def shift(self,row,d,allocation,before):
        assert d>=0
        lo,hi=self.iv[row]
        # Opposite-side shift if not the allocation endpoint.
        if before: self.iv[row]=(lo if row==allocation else lo+d,hi+d)
        else: self.iv[row]=(lo-d,hi if row==allocation else hi-d)
        self.propagate(row)
        if row!=allocation:self.stats[4]+=1
    def reclaim(self,allocation,common):
        full=self.chain(self.root);path=full[full.index(common)+1:]
        before=self.iv[allocation][0]<self.iv[path[0]][0]
        need=self.size(allocation)
        cumulative=0;donor=None
        for j,r in enumerate(path[:-1]):
            space=self.slack_at(r,before)
            assert space>=0
            cumulative+=space
            if cumulative>=need:
                donor=j
                donate=space-(cumulative-need)
                break
        if donor is None:
            donor=len(path)-1
            donate=need+self.slack*donor-cumulative
            reserve=self.slack
            self.stats[3]+=1
        else:reserve=0
        # Start at the donor and move towards the common ancestor.
        for j in reversed(range(donor+1)):
            r=path[j]
            d=donate if j==donor else self.slack_at(r,before)-reserve
            assert d>=0
            lo,hi=self.iv[r]
            self.iv[r]=(lo+d,hi) if before else (lo,hi-d)
            assert 0<self.iv[r][0]<=self.iv[r][1]<MAX
            if r==self.root:self.propagate(r)
            siblings=self.cs[self.p[r]]
            index=siblings.index(r)
            targets=siblings[:index][::-1] if before else siblings[index+1:]
            for target in targets:
                self.shift(target,d,allocation,before)
                if target==allocation:break
        self.stats[1 if before else 2]+=1
    def append(self,p):
        old=copy.deepcopy(self.__dict__)
        try:
            assert len(self.p)<128 and 0<=p<len(self.p)
            r=len(self.p);lo,hi=self.iv[p]
            a=self.iv[self.cs[p][-1]][1]+1 if self.cs[p] else lo
            remaining=hi-a
            assert remaining>=0
            self.p.append(p);self.h.append(self.h[p]+1);self.cs.append([]);self.cs[p].append(r)
            self.iv.append((a,a+(remaining+1)//2-1))
            if remaining==0:
                current=r
                while sz(self.iv[current])<self.size(current):
                    assert current not in (0,self.root)
                    parent=self.p[current]
                    if parent in self.chain(self.root)[:-1]:
                        self.reclaim(current,parent)
                        break
                    current=parent
                else:
                    self.propagate(current);self.stats[0]+=1
            self.validate()
            return r
        except AssertionError:
            self.__dict__=old
            return None
    def decision(self,hint):
        if not 0<=hint<len(self.p):return None
        hchain=self.chain(hint);oldchain=self.chain(self.root)
        if self.root in hchain:a=self.root
        else:
            if self.h[hint]-self.h[self.root]<self.slack:return self.root,self.root
            a=next(x for x in reversed(oldchain) if x in hchain)
        if hint==a:return None
        chain=hchain[hchain.index(a)+1:]
        eligible=[r for r in chain if self.h[hint]-self.h[r]>=self.depth]
        return a,eligible[-1] if eligible else a
    def hint(self,h):
        decision=self.decision(h)
        if decision is None:return None
        a,next=decision
        if self.root==next:return next
        old=copy.deepcopy(self.__dict__)
        try:
            path=self.chain(next)
            idx=path.index(a)
            for p,c in zip(path[idx:],path[idx+1:]):
                kids=self.cs[p];pivot=kids.index(c)
                start,end=self.iv[p];lo=start+self.slack;hi=end-self.slack-1
                for s in kids[:pivot]:
                    n=self.size(s);self.iv[s]=(lo,lo+n-1);lo+=n;self.propagate(s)
                for s in reversed(kids[pivot+1:]):
                    n=self.size(s);self.iv[s]=(hi-n+1,hi);hi-=n;self.propagate(s)
                allocation=(lo,hi)
                assert sz(allocation)>=self.size(c)
                if c==next and not encl(allocation,self.iv[c]):
                    self.iv[c]=(lo+self.slack,hi-self.slack);self.propagate(c)
                self.iv[c]=allocation
            self.root=next;self.stats[5]+=1;self.validate();return next
        except AssertionError:
            self.__dict__=old
            return None

def selected_fixtures():
    for path in sorted((SOURCE/"dags").glob("dag*.json")):
        data=json.loads(path.read_text());seen={data["GenesisID"]:1};p=[0]
        for x in data["Blocks"]:
            p.append(seen[x["ExpectedSelectedParent"]])
            seen[x["ID"]]=len(p)
        yield path.stem,p

def run(cap,depth,slack,ops,start=1):
    model=Model(cap,depth,slack,start)
    records=[]
    for opcode,arg in ops:
        oldstats=model.stats[:];oldroot=model.root
        d=None
        if opcode=="append":result=model.append(arg)
        else:d=model.decision(arg);result=model.hint(arg)
        records.append((opcode,arg,d,result,copy.deepcopy(model) if model.stats!=oldstats or model.root!=oldroot or result is None else None))
    return model,records

def chain_growth(n,parent=0,offset=1):
    ops=[]
    for i in range(n):
        ops += [("append",parent if i==0 else offset+i-1),("hint",offset+i)]
    return ops

def make_cases():
    cases=[]
    for name,p in selected_fixtures():
        ops=[]
        h=[0]
        for i,parent in enumerate(p,1):
            ops.append(("append",parent));h.append(h[parent]+1)
            hint=max(range(len(h)),key=lambda j:(h[j],j))
            ops.append(("hint",hint))
        cases.append(("historical_"+name,65536,2,3,ops,1))
    # Pinned test_add_early_blocks coordinates, remapped labels 1..100 to
    # rows 0..99 and using bounded capacity instead of uint64 maximal.
    ops=[]
    for i in range(2,100):
        ops += [("append",i//2-1),("hint",i-1)]
    ops += [("append",1),("hint",99)]
    cases.append(("historical_early_blocks",2**24,2,5,ops,1))

    # Target both reclaim directions with a compressed sibling branch at
    # origin. Need enough growth on the main branch to move root forward.
    ops=[("append",0),("append",0),("append",0)]
    ops+=chain_growth(12,parent=2,offset=4)
    ops += [("append",1)]*4+[("append",3)]*4
    cases.append(("reclaim_left_right",65536,2,3,ops,1))
    # Explicit reorg threshold: old root has height >= several; hints on
    # side chain cross threshold incrementally, and a shallow hint is ignored.
    ops=chain_growth(10)
    ops += [("append",0),("hint",11)]
    for i in range(12,24):ops += [("append",i-1),("hint",i)]
    ops += [("hint",2),("hint",23),("hint",100)]
    cases.append(("competing_chain",262144,2,3,ops,1))
    # Hysteresis allows a retreat to the common ancestor on a qualifying
    # shorter-depth branch if depth is wider than the hint-height window.
    ops=chain_growth(8)
    ops += [("append",0),("hint",9),("append",9),("hint",10)]
    cases.append(("retreat_to_common",65536,7,1,ops,1))
    # In deliberately small lab capacities, append and concentration can
    # fail. All failure records compare the unchanged exact state.
    cases.append(("exhausted_interval",3,1,1,[("append",0),("append",0),("append",0),("append",1),("hint",0),("hint",9)],1))
    cases.append(("concentration_rejected",16,1,8,[("append",0),("append",1),("hint",2),("append",2),("hint",3),("hint",0)],1))
    cases.append(("row_bound",65536,8,2,[("append",0)]*128+[("hint",999)],1))
    # Root at an elevated coordinate remains within safe u64 arithmetic.
    cases.append(("elevated_coordinates",65536,2,3,chain_growth(12),MAX-65536))

    # Seeded irregular selected trees; only accepted operations inform
    # further fixture generation. Some deliberately exhausted states,
    # disjoint hints and near-threshold reorgs are retained as negatives.
    for seed in range(12):
        rng=random.Random(1000+seed);cap=2**rng.choice([9,12,16]);depth=rng.choice([1,2,3,4]);slack=rng.choice([2,3,5])
        m=Model(cap,depth,slack);ops=[]
        for step in range(55):
            max_h=max(m.h)
            if rng.random()<0.50:
                cand=[i for i,h in enumerate(m.h) if h>=max_h-1]
                p=rng.choice(cand)
            else:p=rng.randrange(len(m.p))
            ops.append(("append",p));r=m.append(p)
            if r is not None and rng.random()<0.85:
                tip=max(range(len(m.p)),key=lambda k:(m.h[k],k)) if rng.random()<.75 else rng.randrange(len(m.p))
                ops.append(("hint",tip));m.hint(tip)
        cases.append((f"seed_{seed:02}",cap,depth,slack,ops,1))
    return cases

def expected_snapshot(model):
    flat=[x for pair in model.iv for x in pair]
    return f"    assert snapshot_is(t,{model.root},{flat},{model.stats})\n"

def emit(cases):
    text="""// Generated by tools/generate_vectors.py from pinned source fixtures
// and an independent recursive Python oracle.
namespace kaspa.reindexroot

fn snapshot_is(t:Tree,root:u64,iv:[u64],expected:[u64])->bool {
    if reindex_root(t)!=root||count(t)*2!=iv.len()||!verify_all(t){return false}
    let s=stats(t)
    if s.normal!=expected[0]||s.before!=expected[1]||s.after!=expected[2]
        ||s.root_reclaim!=expected[3]||s.shifts!=expected[4]||s.moved!=expected[5]{return false}
    for row in 0..count(t) {
        let .Some(got)=row_interval(t,row) else {return false}
        if got.start!=iv[row*2]||got.end!=iv[row*2+1]{return false}
    }
    true
}
fn decision_is(t:Tree,h:u64,a:u64,b:u64)->bool {
    let .Some((start,next))=next_root(t,h) else {return false}
    start==a&&next==b
}
"""
    metrics={"cases":len(cases),"accepted_inserts":0,"rejected_inserts":0,"accepted_hints":0,"rejected_hints":0,"decisions":0,"interval_rows":0,"snapshots":0,"stats":[0]*6}
    for name,cap,depth,slack,ops,start in cases:
        m,records=run(cap,depth,slack,ops,start)
        text+=f'\ntest "{name}" {{\n    let .Some(t)=initialize(Interval {{start:{start},end:{start+cap-1}}},{depth},{slack}) else {{assert false;return}}\n'
        for opcode,arg,d,r,checkpoint in records:
            if opcode=="hint":
                text+=f"    assert decision_is(t,{arg},{d[0]},{d[1]})\n" if d is not None else f"    assert next_root(t,{arg}).is_none()\n"
                metrics["decisions"]+=1
            expr=f"{opcode}(mut t,{arg})"
            text+=f"    assert {expr}==.Some({r})\n" if r is not None else f"    assert {expr}.is_none()\n"
            metrics[("accepted" if r is not None else "rejected")+("_inserts" if opcode=="append" else "_hints")]+=1
            if checkpoint is not None:
                text+=expected_snapshot(checkpoint)
                metrics["interval_rows"]+=len(checkpoint.p);metrics["snapshots"]+=1
        text+=expected_snapshot(m)+"}\n"
        metrics["interval_rows"]+=len(m.p);metrics["snapshots"]+=1
        for j,s in enumerate(m.stats):metrics["stats"][j]+=s
        print(name,len(m.p),m.root,m.stats)
    print(json.dumps(metrics,sort_keys=True))
    return text

def main():
    parser=argparse.ArgumentParser();parser.add_argument("--check",action="store_true")
    args=parser.parse_args();content=emit(make_cases())
    if args.check:assert OUT.read_text()==content,"fixture drift"
    else:OUT.write_text(content)

if __name__=="__main__":main()
