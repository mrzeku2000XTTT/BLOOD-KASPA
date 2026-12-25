"""Independent prune oracle: rebuild surviving DAG direct parents from
original DFS closure and minimal off-chain future roots from survivor tree.
Only interval boundary absorption follows the specified deletion rule;
no covering-item splice or relation swap-removal in expected oracle.
"""
import argparse,copy,gzip,hashlib,json,random
from pathlib import Path
from reference_tree import Model
HERE=Path(__file__).resolve().parents[1]
SOURCE=HERE.parents[1]/"testing/integration/testdata"
OUT=HERE/"oracle_tests.blood"

def ancestors(ps,v):
    seen=set();todo=[v]
    while todo:
        x=todo.pop()
        if x in seen:continue
        seen.add(x);todo.extend(ps[x])
    return seen

def selected_by_height(parents):
    selected=[-1];height=[0]
    for ps in parents[1:]:
        _,p=max(enumerate(ps),key=lambda pair:(height[pair[1]],pair[0]))
        selected.append(p);height.append(height[p]+1)
    return selected

class Pruner:
    def __init__(self,m,parents):
        self.alive=set(range(len(m.p)));self.parent=m.p[:];self.height=m.h[:];self.iv=m.iv[:]
        self.past=[ancestors(parents,b) for b in range(len(m.p))]
        self.orig_ch=[set(m.chain(b)) for b in range(len(m.p))]
        self.root=m.root;self.stats=[0]*6
    def chain(self,b):
        result={b}
        while b:
            b=self.parent[b];result.add(b)
        return result
    def children(self,p):
        return sorted((c for c in self.alive if self.parent[c]==p),key=lambda c:self.iv[c][0])
    def direct(self,b):
        strict=self.past[b]&self.alive-{b}
        return sorted(a for a in strict if not any(a in self.past[c] for c in strict-{a}))
    def covers(self,a):
        off={b for b in self.alive if a in self.past[b] and a not in self.chain(b)}
        return sorted((b for b in off if not ((self.chain(b)-{b})&off)),key=lambda b:self.iv[b][0])
    def can_delete(self,row):
        return row in self.alive and row!=0 and row not in self.orig_ch[self.root]
    def remove(self,row):
        if not self.can_delete(row):return False
        p=self.parent[row];kids=self.children(row);siblings=self.children(p);i=siblings.index(row)
        self.stats[4]+=sum(row in self.covers(a) for a in self.alive-{row})
        self.stats[5]+=sum(row in self.direct(b) for b in self.alive-{row})
        ai,bi=self.iv[row]
        if len(kids)==0:
            self.stats[1]+=1
            if i>0:
                prev=siblings[i-1];self.iv[prev]=(self.iv[prev][0],bi)
        elif len(kids)==1:
            self.stats[2]+=1;self.iv[kids[0]]=(ai,bi)
        else:
            self.stats[3]+=1
            f,l=kids[0],kids[-1];self.iv[f]=(ai,self.iv[f][1]);self.iv[l]=(self.iv[l][0],bi)
        for c in kids:self.parent[c]=p
        self.alive.remove(row);self.stats[0]+=1
        # Independently verify every surviving chain relation via old path
        # and post-deletion pointer path, plus interval strictness/order.
        for b in self.alive:
            assert self.chain(b)==self.orig_ch[b]&self.alive
            for a in self.alive:
                encl=self.iv[a][0]<=self.iv[b][0] and self.iv[b][1]<=self.iv[a][1]
                assert encl==(a in self.chain(b))
        return True

def mask(xs,n):
    bits=[0]*((n+7)//8)
    for x in xs:bits[x//8]|=1<<(x%8)
    return bits

def snapshot(p):
    n=len(p.parent);active=sorted(p.alive)
    text=f"    assert snapshot_is(p,{active},{p.root},{p.stats})\n"
    for b in active:
        a,e=p.iv[b];parent=65535 if b==0 else p.parent[b]
        text+=f"    assert row_is(p,{b},{parent},{p.height[b]},{a},{e},{p.children(b)},{p.covers(b)},{p.direct(b)})\n"
        text+=f"    assert ancestors_are(p,{b},{mask(p.past[b]&p.alive,n)},{mask(p.orig_ch[b]&p.alive,n)})\n"
    return text,len(active),len(active)**2,sum(len(p.covers(a)) for a in active),sum(len(p.direct(b)) for b in active)

def emit(name,parents,selected,cap,depth,slack,hints,seed,limit=None,plan=None):
    m=Model(cap,depth,slack);n=len(parents)
    text=f'\ntest "{name}" {{\n    let .Some(s)=dag_initialize(Interval {{start:1,end:{cap}}},{depth},{slack}) else {{assert false;return}}\n'
    for row in range(1,n):
        assert m.append(selected[row])==row,(name,row)
        text+=f"    assert dag_append(mut s,{selected[row]},{parents[row]})==.Some({row})\n"
        if hints:
            h=max(range(row+1),key=lambda r:(m.h[r],r))
            result=m.hint(h)
            text+=f"    assert dag_hint(mut s,{h})==.Some({result})\n" if result is not None else f"    assert dag_hint(mut s,{h}).is_none()\n"
    p=Pruner(m,parents)
    text+="    let .Some(p)=freeze(s) else {assert false;return}\n"
    counts={"snapshots":0,"rows":0,"pairs_each":0,"cover_rows":0,"relation_rows":0,"rejected":0,"deletes":0}
    def snap():
        nonlocal text
        t,r,pairs,c,rs=snapshot(p);text+=t
        counts["snapshots"]+=1;counts["rows"]+=r;counts["pairs_each"]+=pairs;counts["cover_rows"]+=c;counts["relation_rows"]+=rs
    snap()
    for row in sorted(p.orig_ch[p.root])+[n]:
        assert not p.remove(row)
        text+=f"    assert !prune_can_delete(p,{row})&&!remove(mut p,{row})\n"
        counts["rejected"]+=1
    deletes=list(plan) if plan is not None else [row for row in p.alive if p.can_delete(row)]
    if plan is None:random.Random(seed).shuffle(deletes)
    if limit is not None:deletes=deletes[:limit]
    for j,row in enumerate(deletes):
        assert p.remove(row),(name,row)
        text+=f"    assert prune_can_delete(p,{row})&&remove(mut p,{row})\n"
        text+=f"    assert !alive(p,{row})&&prune_interval(p,{row}).is_none()&&prune_ancestor(p,0,{row}).is_none()\n"
        counts["deletes"]+=1
        if j==0 or j==len(deletes)//2 or j==len(deletes)-1:
            # Exact external independent snapshot after distinct phases.
            snap()
    if deletes:
        text+=f"    assert !remove(mut p,{deletes[0]})&&prune_verify(p)\n"
        counts["rejected"]+=1
    text+="}\n"
    return text,counts,p.stats

def generate():
    text="""// Pinned public DAGs + independent survivor-pruning oracle.
namespace kaspa.reachabilityprune

fn list_eq(a:[u64],b:[u64])->bool {
    if a.len()!=b.len(){return false}
    for j in 0..a.len(){if a[j]!=b[j]{return false}}
    true
}
fn set_eq(a:[u64],b:[u64])->bool {
    if a.len()!=b.len(){return false}
    for x in a {
        let present=for y in b {if x==y{break true}} else {false}
        if !present{return false}
    }
    true
}
fn snapshot_is(p:PruneIndex,want:[u64],root:u64,counters:[u64])->bool {
    if survivor_count(p)!=want.len()||prune_root(p)!=root||!prune_verify(p){return false}
    for row in want{if !alive(p,row){return false}}
    let q=prune_stats(p)
    q.deleted==counters[0]&&q.leaf==counters[1]&&q.sole==counters[2]&&q.multi==counters[3]
        &&q.cover_replacements==counters[4]&&q.relation_replacements==counters[5]
}
fn row_is(p:PruneIndex,row:u64,parent:u64,height:u64,a:u64,b:u64,kids:[u64],covers:[u64],relations:[u64])->bool {
    let .Some(iv)=prune_interval(p,row) else {return false}
    let .Some(cs)=prune_children(p,row) else {return false}
    let .Some(cov)=prune_cover(p,row) else {return false}
    let .Some(ps)=prune_relations(p,row) else {return false}
    prune_parent(p,row)==.Some(parent)&&prune_height(p,row)==.Some(height)&&iv.start==a&&iv.end==b
        &&list_eq(cs,kids)&&list_eq(cov,covers)&&set_eq(ps,relations)
}
fn ancestors_are(p:PruneIndex,b:u64,dag:[u8],chain:[u8])->bool {
    for a in 0..slots(p) {
        if !alive(p,a){continue}
        let d=((dag[a/8].to_u64()>>(a%8))&1)!=0
        let c=((chain[a/8].to_u64()>>(a%8))&1)!=0
        if prune_ancestor(p,a,b)!=.Some(d)||prune_chain(p,a,b)!=.Some(c)||prune_strict(p,a,b)!=.Some(c&&a!=b){return false}
    }
    true
}
"""
    total={"cases":0,"inserted":0,"snapshots":0,"rows":0,"pairs_each":0,"cover_rows":0,"relation_rows":0,"rejected":0,"deletes":0};stats=[0]*6
    def add(name,parents,selected,cap,depth,slack,hints,seed,limit=None,plan=None,comment=None):
        nonlocal text
        if comment:text+="\n// "+comment+"\n"
        out,c,s=emit(name,parents,selected,cap,depth,slack,hints,seed,limit,plan)
        text+=out;total["cases"]+=1;total["inserted"]+=len(parents)-1
        for k,v in c.items():total[k]+=v
        for j,v in enumerate(s):stats[j]+=v
        print(name,len(parents),c,s)
    # Actual pinned test DAG shape (block labels as source indices):
    manual=[[],[0],[1],[1],[2,3],[4],[1],[5,6],[1],[1],[7,8,9],[1],[11,10]]
    for i in range(3):
        add("source_manual_"+str(i),manual,selected_by_height(manual),65536,10,5,False,10+i)
    for p in sorted((SOURCE/"dags").glob("dag*.json")):
        raw=p.read_bytes();d=json.loads(raw)
        ids=["origin",d["GenesisID"]]+[b["ID"] for b in d["Blocks"]]
        pos={v:i for i,v in enumerate(ids)}
        parents=[[],[0]]+[[pos[x] for x in b["Parents"]] for b in d["Blocks"]]
        selected=[-1,0]+[pos[b["ExpectedSelectedParent"]] for b in d["Blocks"]]
        add("upstream_"+p.stem,parents,selected,65536,2,3,False,len(ids),
            comment=p.name+" SHA256 "+hashlib.sha256(raw).hexdigest())
    for p in sorted((SOURCE/"reachability").glob("*.json.gz")):
        raw=p.read_bytes();full=json.loads(gzip.decompress(raw))
        prefix=32 if "2^12" in p.name else 40 if "2^13" in p.name else 48
        blocks=full[:prefix-1];ids=["origin"]+[b["id"] for b in blocks];pos={v:i for i,v in enumerate(ids)}
        parents=[[],[0]]+[[pos[x] for x in b["parents"]] for b in blocks[1:]]
        add("historical_"+p.name[:-8],parents,selected_by_height(parents),2**24,3,5,True,prefix,limit=12,
            comment=p.name+" SHA256 "+hashlib.sha256(raw).hexdigest()+f"; first {prefix-1} blocks + ORIGIN")
    # Explicit order inversion and FCS expansion, plus filtered rel-parent
    # grandparents. Remove row3 (with two children), then row1.
    parents=[[],[0],[0],[1,2],[3],[3],[1],[4,6],[2,5]]
    selected=[-1,0,0,1,3,3,1,4,5]
    # row8 parents [2,5] would be related via 3; use independent row2 only or [5,6].
    parents[8]=[5,6]
    add("fcs_expansion_and_order_inversion",parents,selected,65536,5,2,False,1,plan=[3,1,8,5,4,7,6,2])
    for seed in range(6):
        rng=random.Random(20261224+seed);parents=[[]];selected=[-1]
        for row in range(1,25):
            cand=list(range(row));rng.shuffle(cand);limit=rng.randint(1,4);ps=[]
            for x in cand:
                if all(x not in ancestors(parents,y) and y not in ancestors(parents,x) for y in ps):ps.append(x)
                if len(ps)==limit:break
            parents.append(ps);selected.append(ps[0])
        add("synthetic_"+str(seed),parents,selected,262144,2+seed%2,2+seed%3,seed%2==0,seed)
    print(json.dumps({**total,"stats":stats},sort_keys=True))
    return text

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--check",action="store_true")
    args=p.parse_args();text=generate()
    if args.check:assert OUT.read_text()==text
    else:OUT.write_text(text)
